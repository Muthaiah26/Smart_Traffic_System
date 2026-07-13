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
    st.markdown('<div class="section-title">Live KPIs</div>', unsafe_allow_html=True)

    response = st.session_state.latest_response
    metrics = safe_get(response, "metrics", {}) or {}
    decision = safe_get(response, "decision", {}) or {}

    vehicle_count = metrics.get("vehicle_count", 0)
    avg_speed = metrics.get("average_speed", 0)
    moving = metrics.get("moving_vehicles", 0)
    stopped = metrics.get("stopped_vehicles", 0)

    congestion = clean(decision.get("Predicted_Congestion"), "N/A")
    signal_time = clean(decision.get("Recommended_Signal_Time"))
    delay = clean(decision.get("Estimated_Delay_Min"))
    priority = clean(decision.get("Priority_Level"), "N/A")

    cols = st.columns(9)

    with cols[0]:
        _card("Vehicle Count", fmt_number(vehicle_count, 0), accent=COLORS["accent_cyan"])
    with cols[1]:
        _card("Avg Speed", fmt_number(avg_speed, 1), " m/s", accent=COLORS["accent_blue"])
    with cols[2]:
        _card("Congestion", congestion, accent=level_color(congestion, "congestion"))
    with cols[3]:
        _card("Signal Time", fmt_number(signal_time, 0) if signal_time is not None else "—",
              " s", accent=COLORS["accent_violet"])
    with cols[4]:
        _card("Est. Delay", fmt_number(delay, 1) if delay is not None else "—",
              " min", accent=COLORS["warning"])
    with cols[5]:
        _card("Priority", priority, accent=level_color(priority, "alert"))
    with cols[6]:
        _card("Queue Length*", fmt_number(stopped, 0), accent=COLORS["danger"],
              sub="proxy: stopped vehicles")
    with cols[7]:
        _card("Moving", fmt_number(moving, 0), accent=COLORS["success"])
    with cols[8]:
        _card("Stopped", fmt_number(stopped, 0), accent=COLORS["danger"])
