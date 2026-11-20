import streamlit as st

from dashboard.config import COLORS
from dashboard.utils.formatting import fmt_number, level_color, safe_get, clean


def _card(label, value, unit="", accent=None, sub=None):
    accent = accent or COLORS["accent_cyan"]
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="kpi-card" style="--kpi-accent:{accent};">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}<span class="kpi-unit">{unit}</span></div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_cards():
    st.markdown('<div class="section-title">Live ITS Traffic KPIs</div>', unsafe_allow_html=True)

    response = st.session_state.latest_response
    metrics = safe_get(response, "metrics", {}) or {}
    decision = safe_get(response, "decision", {}) or {}

    vehicle_count = metrics.get("vehicle_count", 0)
    avg_speed_ms = metrics.get("average_speed", 0.0)
    avg_speed_kmh = metrics.get("average_speed_kmh", round(avg_speed_ms * 3.6, 1))
    moving = metrics.get("moving_vehicles", 0)
    stopped = metrics.get("stopped_vehicles", 0)
    stopped_pct = metrics.get("stopped_percent", round((stopped / max(1, vehicle_count)) * 100, 1))

    inflow = metrics.get("inflow_per_minute", 0)
    outflow = metrics.get("outflow_per_minute", 0)

    congestion = clean(decision.get("Predicted_Congestion"), "N/A")
    signal_time = clean(decision.get("Recommended_Signal_Time"))
    delay = clean(decision.get("Estimated_Delay_Min"))

    signal_mode = st.session_state.get("signal_mode", "AI ADAPTIVE")

    cols = st.columns(9)

    with cols[0]:
        _card(
            "Active Vehicles",
            fmt_number(vehicle_count, 0),
            accent=COLORS["accent_cyan"],
            sub=f"▲ +{inflow}/m  ▼ -{outflow}/m"
        )
    with cols[1]:
        _card(
            "Avg Speed",
            fmt_number(avg_speed_kmh, 1),
            " km/h",
            accent=COLORS["accent_blue"],
            sub=f"{avg_speed_ms:.1f} m/s flow"
        )
    with cols[2]:
        _card(
            "Congestion",
            congestion,
            accent=level_color(congestion, "congestion"),
            sub="AI Model Index"
        )
    with cols[3]:
        _card(
            "Signal Time",
            fmt_number(signal_time, 0) if signal_time is not None else "—",
            " s",
            accent=COLORS["accent_violet"],
            sub=signal_mode
        )
    with cols[4]:
        _card(
            "Est. Delay",
            fmt_number(delay, 1) if delay is not None else "—",
            " min",
            accent=COLORS["warning"],
            sub="Corridor wait"
        )
    with cols[5]:
        _card(
            "Stopped Ratio",
            f"{stopped_pct:.0f}",
            "%",
            accent=COLORS["danger"] if stopped_pct > 35 else COLORS["warning"],
            sub="Queue density"
        )
    with cols[6]:
        _card(
            "Queue Length",
            fmt_number(stopped, 0),
            accent=COLORS["danger"],
            sub="At Stop Bars"
        )
    with cols[7]:
        _card(
            "Moving Platoon",
            fmt_number(moving, 0),
            accent=COLORS["success"],
            sub="Free movement"
        )
    with cols[8]:
        _card(
            "Throughput",
            fmt_number(outflow, 0),
            "/min",
            accent=COLORS["accent_cyan"],
            sub="Junction clear"
        )
