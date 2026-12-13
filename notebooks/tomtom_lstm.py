#!/usr/bin/env python3

import argparse
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests

# ----------------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------------
BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "data")
MODEL_DIR = os.path.join(BASE, "models")
OUT_DIR = os.path.join(BASE, "outputs")
LOG_CSV = os.path.join(DATA_DIR, "tomtom_traffic_log.csv")

# APPROXIMATE junction coordinates. Verify on a map and, for better data, replace
# each with a point ON a busy approach road (TomTom snaps to the nearest segment).
JUNCTIONS = {
    "Gemini":    (13.0504, 80.2512),
    "Central":   (13.0827, 80.2707),
    "Kathipara": (13.0069, 80.2206),
    "Saidapet":  (13.0213, 80.2231),
}

IST = timezone(timedelta(hours=5, minutes=30))
TOMTOM_URL = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

STEP_MIN = 5      # sampling step the model works in (keep equal to --interval)
SEQ_LEN = 12      # look-back window: 12 steps = 1 hour
HORIZON = 3       # predict 3 steps ahead = 15 minutes
FREE_DAILY_LIMIT = 2500   # TomTom free non-tile requests/day (confirm on their pricing page)

FEATURES = [
    "congestion_index", "current_speed", "travel_time_ratio",
    "temperature", "humidity", "precipitation", "wind_speed", "pressure",
    "hour_sin", "hour_cos", "dow_sin", "dow_cos", "is_peak",
]
LOG_COLUMNS = [
    "timestamp", "junction", "lat", "lon", "current_speed", "free_flow_speed",
    "current_travel_time", "free_flow_travel_time", "confidence", "road_closure",
    "congestion_index", "temperature", "humidity", "precipitation",
    "wind_speed", "pressure",
]


def get_key(cli_key):
    key = cli_key or os.environ.get("TOMTOM_API_KEY")
    if not key:
        sys.exit("No API key. Set TOMTOM_API_KEY or pass --key.")
    return key


def label_congestion(ci):
    if ci < 0.15:
        return "Low"
    if ci < 0.35:
        return "Medium"
    if ci < 0.55:
        return "High"
    return "Severe"


# ----------------------------------------------------------------------------
# DATA SOURCES
# ----------------------------------------------------------------------------
def fetch_tomtom(session, key, lat, lon):
    """One TomTom Flow Segment Data call -> dict of numeric fields."""
    r = session.get(TOMTOM_URL, timeout=15,
                    params={"key": key, "point": f"{lat},{lon}", "unit": "KMPH"})
    if r.status_code == 429:
        raise RuntimeError("TomTom rate limit reached (429). Increase --interval.")
    if r.status_code in (401, 403):
        raise RuntimeError("TomTom rejected the key (401/403). Check the key and "
                           "that the Traffic API is enabled for it.")
    r.raise_for_status()
    d = r.json()["flowSegmentData"]
    cur, free = float(d["currentSpeed"]), float(d["freeFlowSpeed"])
    return {
        "current_speed": cur,
        "free_flow_speed": free,
        "current_travel_time": float(d.get("currentTravelTime", np.nan)),
        "free_flow_travel_time": float(d.get("freeFlowTravelTime", np.nan)),
        "confidence": float(d.get("confidence", np.nan)),
        "road_closure": int(bool(d.get("roadClosure", False))),
        "congestion_index": float(np.clip(1.0 - cur / free, 0.0, 1.0)) if free > 0 else np.nan,
    }


def fetch_weather(session, lat, lon):
    """Free Open-Meteo current weather (no key). Returns NaNs on failure."""
    empty = dict(temperature=np.nan, humidity=np.nan, precipitation=np.nan,
                 wind_speed=np.nan, pressure=np.nan)
    try:
        r = session.get(WEATHER_URL, timeout=15, params={
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,"
                       "wind_speed_10m,surface_pressure"})
        r.raise_for_status()
        c = r.json()["current"]
        return dict(temperature=c["temperature_2m"], humidity=c["relative_humidity_2m"],
                    precipitation=c["precipitation"], wind_speed=c["wind_speed_10m"],
                    pressure=c["surface_pressure"])
    except Exception as e:  # weather is optional; never stop collection for it
        print(f"  (weather unavailable: {e})")
        return empty


# ----------------------------------------------------------------------------
# COMMAND: check / collect
# ----------------------------------------------------------------------------
def cmd_check(args):
    key = get_key(args.key)
    with requests.Session() as s:
        for name, (lat, lon) in JUNCTIONS.items():
            d = fetch_tomtom(s, key, lat, lon)
            print(f"{name:10s} speed {d['current_speed']:5.1f} km/h | free-flow "
                  f"{d['free_flow_speed']:5.1f} | congestion {d['congestion_index']:.2f} "
                  f"({label_congestion(d['congestion_index'])}) | confidence {d['confidence']:.2f}")
    print("Key works.")


def cmd_collect(args):
    key = get_key(args.key)
    per_day = len(JUNCTIONS) * (24 * 60 / args.interval)
    print(f"Planned usage: about {per_day:.0f} TomTom calls/day "
          f"(free limit shown by TomTom: {FREE_DAILY_LIMIT}/day, confirm on their site).")
    if per_day > FREE_DAILY_LIMIT:
        print("WARNING: above the free limit. Use a larger --interval or fewer junctions.")
    if args.interval != STEP_MIN:
        print(f"NOTE: training resamples to {STEP_MIN} min; keep --interval {STEP_MIN} for best results.")

    os.makedirs(DATA_DIR, exist_ok=True)
    end = time.time() + args.hours * 3600
    cycle = 0
    with requests.Session() as s:
        while time.time() < end:
            t0 = time.time()
            now = datetime.now(IST).replace(tzinfo=None, microsecond=0)
            rows = []
            for name, (lat, lon) in JUNCTIONS.items():
                try:
                    row = {"timestamp": now, "junction": name, "lat": lat, "lon": lon}
                    row.update(fetch_tomtom(s, key, lat, lon))
                    row.update(fetch_weather(s, lat, lon))
                    rows.append(row)
                except RuntimeError as e:      # key / limit problems: stop cleanly
                    print(f"STOP: {e}")
                    _append(rows)
                    return
                except Exception as e:          # network blips: skip this reading
                    print(f"  {name}: skipped ({e})")
            _append(rows)
            cycle += 1
            print(f"[{now}] cycle {cycle}: saved {len(rows)} rows -> {LOG_CSV}")
            time.sleep(max(1, args.interval * 60 - (time.time() - t0)))
    print("Collection finished.")


def _append(rows):
    if not rows:
        return
    df = pd.DataFrame(rows).reindex(columns=LOG_COLUMNS)
    df.to_csv(LOG_CSV, mode="a", header=not os.path.exists(LOG_CSV), index=False)


# ----------------------------------------------------------------------------
# TRAINING
# ----------------------------------------------------------------------------
def prepare_frame(log_path, junction):
    """Log -> regular 5-minute table with model features for one junction."""
    df = pd.read_csv(log_path, parse_dates=["timestamp"])
    df = df[df["junction"] == junction].drop_duplicates("timestamp").sort_values("timestamp")
    if df.empty:
        return df
    df["travel_time_ratio"] = df["current_travel_time"] / df["free_flow_travel_time"]
    num = ["congestion_index", "current_speed", "travel_time_ratio", "temperature",
           "humidity", "precipitation", "wind_speed", "pressure"]
    df = df.set_index("timestamp")[num].resample(f"{STEP_MIN}min").mean()
    df[["congestion_index", "current_speed", "travel_time_ratio"]] = (
        df[["congestion_index", "current_speed", "travel_time_ratio"]].interpolate(limit=3))
    df = df.dropna(subset=["congestion_index", "current_speed", "travel_time_ratio"])
    df[["temperature", "humidity", "precipitation", "wind_speed", "pressure"]] = (
        df[["temperature", "humidity", "precipitation", "wind_speed", "pressure"]]
        .ffill().bfill().fillna(0.0))
    h, d = df.index.hour + df.index.minute / 60.0, df.index.dayofweek
    df["hour_sin"], df["hour_cos"] = np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)
    df["dow_sin"], df["dow_cos"] = np.sin(2 * np.pi * d / 7), np.cos(2 * np.pi * d / 7)
    df["is_peak"] = (((df.index.hour >= 7) & (df.index.hour <= 10)) |
                     ((df.index.hour >= 16) & (df.index.hour <= 20))).astype(int)
    return df[FEATURES]


def make_sequences(arr, seq_len, horizon):
    X, y = [], []
    for i in range(len(arr) - seq_len - horizon + 1):
        X.append(arr[i:i + seq_len])
        y.append(arr[i + seq_len - 1 + horizon, 0])   # column 0 = congestion_index
    return np.array(X), np.array(y)


def train_junction(junction, args):
    import joblib
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    from sklearn.preprocessing import MinMaxScaler
    import tensorflow as tf
    from tensorflow.keras.callbacks import EarlyStopping
    from tensorflow.keras.layers import LSTM, Dense, Dropout, Input
    from tensorflow.keras.models import Sequential

    df = prepare_frame(args.log, junction)
    if len(df) < args.min_rows:
        print(f"[{junction}] only {len(df)} usable rows (need {args.min_rows}). "
              f"Keep collecting - ideally 2+ weeks. Skipped.")
        return None

    n_train = int(len(df) * 0.8)                       # chronological split, no shuffling
    scaler = MinMaxScaler().fit(df.iloc[:n_train].values)   # fit on TRAIN only (no leakage)
    scaled = scaler.transform(df.values)
    X, y = make_sequences(scaled, SEQ_LEN, HORIZON)
    split = n_train - SEQ_LEN - HORIZON + 1
    X_tr, X_te, y_tr, y_te = X[:split], X[split:], y[:split], y[split:]
    if len(X_te) < 10:
        print(f"[{junction}] not enough data for a test set. Skipped.")
        return None

    tf.keras.utils.set_random_seed(42)
    model = Sequential([
        Input(shape=(SEQ_LEN, len(FEATURES))),
        LSTM(64, return_sequences=True), Dropout(0.2),
        LSTM(32), Dropout(0.2),
        Dense(16, activation="relu"), Dense(1),
    ])
    model.compile(optimizer="adam", loss="mse")
    model.fit(X_tr, y_tr, validation_split=0.15, epochs=args.epochs, batch_size=64,
              verbose=0 if args.quiet else 1,
              callbacks=[EarlyStopping(patience=5, restore_best_weights=True)])

    lo, rng = scaler.data_min_[0], scaler.data_range_[0]
    inv = lambda v: np.clip(np.asarray(v).flatten() * rng + lo, 0.0, 1.0)
    pred, actual = inv(model.predict(X_te, verbose=0)), inv(y_te)
    naive = inv(X_te[:, -1, 0])                        # baseline: "stays as it is now"

    rmse = float(np.sqrt(mean_squared_error(actual, pred)))
    mae, r2 = mean_absolute_error(actual, pred), r2_score(actual, pred)
    mae_naive = mean_absolute_error(actual, naive)
    print(f"[{junction}] rows={len(df)}  RMSE={rmse:.4f}  MAE={mae:.4f}  R2={r2:.3f}  "
          f"| baseline MAE={mae_naive:.4f}  "
          f"({'LSTM beats baseline' if mae < mae_naive else 'LSTM does NOT beat baseline yet - collect more data'})")

    os.makedirs(args.model_dir, exist_ok=True)
    os.makedirs(args.out_dir, exist_ok=True)
    model.save(os.path.join(args.model_dir, f"lstm_tomtom_{junction}.keras"))
    joblib.dump(scaler, os.path.join(args.model_dir, f"scaler_tomtom_{junction}.joblib"))

    target_idx = df.index[SEQ_LEN - 1 + HORIZON:][split:split + len(X_te)]
    out = pd.DataFrame({
        "Timestamp": target_idx,
        "Actual_Congestion_Index": actual,
        "Predicted_Congestion_Index": pred,
        "Predicted_Label": [label_congestion(v) for v in pred],
        "Horizon_Minutes": HORIZON * STEP_MIN,
    })
    out.to_csv(os.path.join(args.out_dir, f"tomtom_predictions_{junction}.csv"), index=False)

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        n = min(500, len(actual))
        plt.figure(figsize=(14, 5))
        plt.plot(actual[:n], label="Actual (TomTom)")
        plt.plot(pred[:n], label=f"LSTM, {HORIZON * STEP_MIN} min ahead")
        plt.title(f"Congestion index prediction - {junction}")
        plt.xlabel("5-minute steps"); plt.ylabel("Congestion index"); plt.legend()
        plt.savefig(os.path.join(args.out_dir, f"tomtom_plot_{junction}.png"), dpi=120, bbox_inches="tight")
        plt.close()
    except Exception:
        pass
    return {"junction": junction, "rmse": rmse, "mae": mae, "r2": r2, "baseline_mae": mae_naive}


def cmd_train(args):
    if not os.path.exists(args.log):
        sys.exit(f"No log file at {args.log}. Run 'collect' first.")
    names = [args.junction] if args.junction else list(JUNCTIONS)
    results = [r for r in (train_junction(j, args) for j in names) if r]
    if results:
        pd.DataFrame(results).to_csv(os.path.join(args.out_dir, "tomtom_lstm_metrics.csv"), index=False)
        print(f"\nSaved models to {args.model_dir} and outputs to {args.out_dir}")


# ----------------------------------------------------------------------------
# SELF-TEST (synthetic data, only checks that the code runs)
# ----------------------------------------------------------------------------
def cmd_selftest(args):
    print("SELF-TEST on SYNTHETIC data. These numbers are NOT results.")
    rng = np.random.default_rng(0)
    idx = pd.date_range("2026-01-01", periods=12 * 24 * 10, freq=f"{STEP_MIN}min")
    rows = []
    for name, (lat, lon) in JUNCTIONS.items():
        hr = idx.hour + idx.minute / 60
        base = 0.15 + 0.45 * np.exp(-((hr - 9) ** 2) / 4) + 0.5 * np.exp(-((hr - 18) ** 2) / 5)
        ci = np.clip(base * (1 - 0.3 * (idx.dayofweek >= 5)) + rng.normal(0, 0.04, len(idx)), 0, 1)
        free = 50.0
        df = pd.DataFrame({"timestamp": idx, "junction": name, "lat": lat, "lon": lon,
                           "current_speed": free * (1 - ci), "free_flow_speed": free,
                           "current_travel_time": 100 / (1 - ci + 1e-3), "free_flow_travel_time": 100.0,
                           "confidence": 0.9, "road_closure": 0, "congestion_index": ci,
                           "temperature": 30 + rng.normal(0, 1, len(idx)), "humidity": 70.0,
                           "precipitation": 0.0, "wind_speed": 10.0, "pressure": 1005.0})
        rows.append(df)
    tmp = tempfile.mkdtemp()
    log = os.path.join(tmp, "synthetic_log.csv")
    pd.concat(rows).to_csv(log, index=False)
    args.log, args.model_dir, args.out_dir = log, os.path.join(tmp, "m"), os.path.join(tmp, "o")
    args.junction, args.epochs, args.min_rows, args.quiet = "Kathipara", 4, 200, True
    cmd_train(args)
    print("Self-test finished: training pipeline works.")


# ----------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(description="Train the traffic LSTM from TomTom live data.")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="test the API key with one call per junction")
    c.add_argument("--key")
    c.set_defaults(fn=cmd_check)

    c = sub.add_parser("collect", help="log live TomTom + weather data to CSV")
    c.add_argument("--key")
    c.add_argument("--interval", type=float, default=STEP_MIN, help="minutes between polls (default 5)")
    c.add_argument("--hours", type=float, default=24, help="how long to run (default 24)")
    c.set_defaults(fn=cmd_collect)

    c = sub.add_parser("train", help="train the LSTM on the collected log")
    c.add_argument("--junction", choices=list(JUNCTIONS), help="one junction (default: all)")
    c.add_argument("--log", default=LOG_CSV)
    c.add_argument("--epochs", type=int, default=40)
    c.add_argument("--min-rows", type=int, default=2000, help="min 5-min rows needed (about 1 week)")
    c.add_argument("--model-dir", default=MODEL_DIR)
    c.add_argument("--out-dir", default=OUT_DIR)
    c.add_argument("--quiet", action="store_true")
    c.set_defaults(fn=cmd_train)

    c = sub.add_parser("selftest", help="run the training pipeline on synthetic data")
    c.set_defaults(fn=cmd_selftest)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
