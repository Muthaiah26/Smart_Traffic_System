import streamlit as st

from dashboard.config import APP_TITLE, APP_SUBTITLE
from dashboard.utils.formatting import fmt_time, status_color


def render_header():
    status = st.session_state.sim_status
    color = status_color(status)

    metrics = {}
    if st.session_state.latest_response and st.session_state.latest_response.get("success"):
        metrics = st.session_state.latest_response.get("metrics", {}) or {}

    sim_time = fmt_time(metrics.get("simulation_time", 0))
    city = st.session_state.city.title()
    junction = st.session_state.junction.title()

    st.markdown(
        f"""
        <div class="app-header">
            <div>
                <div class="app-title">🚦 {APP_TITLE}</div>
                <div class="app-subtitle">{APP_SUBTITLE}</div>
            </div>
            <div class="header-meta">
                <div class="meta-chip">📍 {city} / {junction}</div>
                <div class="meta-chip">⏱ Sim Time&nbsp; {sim_time}</div>
                <div class="status-pill">
                    <span class="status-dot" style="background:{color}; color:{color};"></span>
                    {status}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
