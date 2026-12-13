import os
import sys

import streamlit as st

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_THIS_DIR)
for path in (_PROJECT_ROOT, _THIS_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)

from dashboard.styles.theme import inject_global_css
from dashboard.utils.session_state import (
    init_session_state, push_history, STATUS_RUNNING,
)
from dashboard.utils import api_client
from dashboard.config import POLL_INTERVAL_MS, MAX_SIMULATION_STEPS

from dashboard.components.header import render_header
from dashboard.components.sidebar import render_sidebar
from dashboard.components.kpi_cards import render_kpi_cards
from dashboard.components.map_view import render_map
from dashboard.components.operator_panel import (
    render_operator_status,
    render_operator_controls,
)
from dashboard.components.ai_panel import render_ai_panel
from dashboard.components.charts import render_charts
from dashboard.components.benchmark_view import render_benchmark_view

st.set_page_config(
    page_title="AI Smart Traffic Management System",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
inject_global_css()

# Sidebar renders outside the polling fragment so control buttons stay responsive.
render_sidebar()


@st.fragment(run_every="1000ms" if st.session_state.sim_status == STATUS_RUNNING else None)
def header_section():
    render_header()


header_section()


@st.fragment(run_every=f"{POLL_INTERVAL_MS}ms" if st.session_state.sim_status == STATUS_RUNNING else None)
def live_section():
    # -------------------------------------------------------------
    # Live step: only when RUNNING do we pull a new frame.
    # Passes speed multiplier, scenario time-of-day clock, and rain flag.
    # -------------------------------------------------------------
    if st.session_state.sim_status == STATUS_RUNNING:
        if st.session_state.step_count >= MAX_SIMULATION_STEPS:
            try:
                api_client.stop_simulation()
            except Exception:
                pass
            st.session_state.sim_status = "STOPPED"
            st.toast(f"Simulation reached step limit ({MAX_SIMULATION_STEPS}) and stopped.")
            st.rerun()
        else:
            try:
                speed = float(st.session_state.get("sim_speed", 1.0))
                scenario_clock = st.session_state.get("sim_clock", None)
                rain_active = 1 if st.session_state.get("rain_enabled", False) else 0

                response = api_client.step_simulation(
                    num_steps=speed,
                    scenario_time=scenario_clock,
                    rain_flag=rain_active
                )
                if response.get("success"):
                    st.session_state.latest_response = response
                    st.session_state.step_count += 1
                    push_history(response.get("metrics", {}) or {}, response.get("decision", {}) or {})
                    st.session_state.error_message = None
                else:
                    st.session_state.error_message = response.get("message", "Simulation step failed.")
                    st.session_state.sim_status = "STOPPED"
                    st.rerun()
            except Exception as exc:
                st.session_state.error_message = f"Simulation error: {exc}"
                st.session_state.sim_status = "STOPPED"
                st.rerun()

    if st.session_state.get("error_message"):
        st.error(st.session_state.error_message)

    main_col, right_col = st.columns([3, 1], gap="medium")

    with main_col:
        render_kpi_cards()
        render_map()
        render_operator_status()

    with right_col:
        render_ai_panel()


tab_live, tab_benchmark = st.tabs(["🚦 Live Control Center", "📊 Autonomous Benchmarks & Evaluation"])

with tab_live:
    live_section()
    render_operator_controls()

    @st.fragment(run_every="2000ms" if st.session_state.sim_status == STATUS_RUNNING else None)
    def charts_section():
        render_charts()

    charts_section()

with tab_benchmark:
    render_benchmark_view()
