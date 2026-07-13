# AI Smart Traffic Management System — Traffic Authority Dashboard

A production-style, dark-glassmorphism control-center frontend that
consumes your **existing, unmodified** `SimulationService` backend.
Nothing in `simulation/` was changed — this ships as a drop-in
`dashboard/` folder only.

```
Dashboard (Streamlit + PyDeck + Plotly)
        │
        ▼
SimulationService.initialize() / .start() / .run_step() / .stop()
        │
        ▼
SimulationController → TraciController → SUMO
```

The dashboard **never** imports `TraciController` or `traci` directly —
every single data point on screen came from a `run_step()` response.

---

## 1. Install

Drop the `dashboard/` folder into your existing project root so it sits
next to `simulation/`:

```
SMART_TRAFFIC_SYSTEM/
├── dashboard/        <-- this deliverable
├── simulation/        (your existing, untouched backend)
└── outputs/
```

Install dependencies (ideally in the same environment where
`traci`/`sumolib`/SUMO are already working):

```bash
pip install -r dashboard/requirements.txt
```

## 2. Run

From the `SMART_TRAFFIC_SYSTEM/` project root:

```bash
streamlit run dashboard/app.py
```

Use the sidebar **Start** button — it calls
`initialize(city, junction)` then `start()`. While running, the app
polls `run_step()` every **150ms** (`dashboard/config.py →
POLL_INTERVAL_MS`) via `streamlit-autorefresh`, so the whole UI —
map, KPIs, AI panel, charts — redraws live, frame by frame.

`Pause` stops polling without tearing down SUMO. `Stop` calls
`SimulationService.stop()`. `Reset` tears down the cached service so
the next `Start` creates a brand-new SUMO/TraCI process.

## 3. Folder structure

```
dashboard/
├── app.py                  # orchestration + the live polling loop only
├── config.py                # paths, poll interval, color palette
├── requirements.txt
├── components/
│   ├── header.py             # top bar: title, city/junction, sim clock, status
│   ├── sidebar.py             # city/junction/date/time + start/pause/stop/reset
│   ├── kpi_cards.py            # 9 live KPI cards
│   ├── map_view.py              # PyDeck live vehicle map + signal-state strip
│   ├── ai_panel.py               # right-hand AI Decision Engine panel
│   └── charts.py                  # bottom live Plotly charts
├── utils/
│   ├── api_client.py         # the ONLY module allowed to call SimulationService
│   ├── session_state.py       # st.session_state schema + rolling chart history
│   ├── formatting.py           # NaN-safe getters, number/time/badge formatting
│   └── icons.py                  # in-memory vehicle icon atlas (car/bus/truck/moto)
└── styles/
    └── theme.py               # dark glassmorphism CSS injection
```

## 4. Honest notes on backend field coverage

Everything shown is sourced from your real response shape
(`common/response.py`). Two spots are worth knowing about so nothing
looks like it's silently fabricated:

- **Traffic light positions.** `TraciController.get_traffic_light_data()`
  returns `{id, phase, remaining_duration, state}` — no coordinates.
  Signals therefore **cannot** be geo-plotted on the live map without
  a backend change (which was out of scope). They're shown instead as
  a live "Traffic Signal States" strip under the map, one colored dot
  per signal head parsed from the `state` string (e.g. `"GrGr"`).
  If you later want them pinned on the map, the cheapest backend
  addition would be `traci.junction.getPosition(tls_id)` added to
  `get_traffic_light_data()`.

- **Queue Length / Waiting Vehicles.** `MetricsEngine.calculate_metrics()`
  doesn't currently emit a dedicated queue-length metric (and its
  zero-vehicle branch returns a different key set than the normal
  branch — worth a look on the backend side). The dashboard uses
  `stopped_vehicles` (speed < 0.5 m/s) as a labeled proxy for both the
  "Queue Length" KPI card and chart, and is captioned as such.

- **NaN-safety.** Decision fields come straight from a CSV row via
  pandas; empty cells arrive as `NaN`, which is truthy in plain
  Python. `utils/formatting.py` treats `None`/`NaN` identically
  everywhere so you get a clean "—" / "N/A" instead of the literal
  text `"nan"`.

## 5. Scaling to multiple cities/junctions

`sidebar.py` scans `simulation/networks/<city>/<junction>/` at runtime
and populates both selectors dynamically — add a new city/junction
folder with a `simulation.sumocfg` and it shows up automatically, with
zero dashboard code changes.

## 6. Vehicle shapes & rotation

An earlier version rendered vehicles with PyDeck's `IconLayer` and a
base64 PNG icon atlas. Streamlit's DeckGL renderer parses every layer
prop *string* looking for JS accessor expressions, and it chokes on
`"data:image/png;base64,..."` with `Unexpected ":" at character 4` —
IconLayer + inline data-URI atlases are unreliable inside
`st.pydeck_chart`.

Fix: `utils/icons.py` now computes a small literal polygon per
vehicle in Python — a triangle for cars/motorcycles, a rectangle for
buses/trucks — rotated using the vehicle's real TraCI `angle`, and
`map_view.py` renders these with `PolygonLayer`. Since the coordinates
are plain numbers (not strings), there's nothing for the JS parser to
misinterpret, and it renders reliably every 150ms as vehicles move.

## 7. Tested against

Every module was import-checked and the full app was booted headlessly
end-to-end against a scripted mock of `traci`/`sumolib` (SUMO isn't
installed in this build environment) to validate the exact response
shape your `SimulationService.run_step()` produces. You should still
do one live smoke test with real SUMO on your machine before a demo,
since the mock can't catch SUMO/network-file-specific issues (e.g. an
unusual `vType` naming convention affecting icon classification).
