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
from dashboard.components.ai_panel import render_ai_panel
from dashboard.components.charts import render_charts

st.set_page_config(
    page_title="AI Smart Traffic Management System",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
inject_global_css()

# Sidebar and header are OUTSIDE the fragment, so they render once per
# genuine user interaction (clicking Start/Stop/etc) and are never
# rebuilt by the live polling loop -- no more "whole page refresh" feel.
render_sidebar()
render_header()


@st.fragment(run_every=f"{POLL_INTERVAL_MS}ms" if st.session_state.sim_status == STATUS_RUNNING else None)
def live_section():
    # -------------------------------------------------------------
    # Live step: only when RUNNING do we pull a new frame. This
    # function reruns on its own timer -- the rest of app.py does not.
    # -------------------------------------------------------------
    if st.session_state.sim_status == STATUS_RUNNING:
        # Bounded run: stop automatically once the configured duration
        # is reached instead of running indefinitely.
        if st.session_state.step_count >= MAX_SIMULATION_STEPS:
            try:
                api_client.stop_simulation()
            except Exception:
                pass
            st.session_state.sim_status = "STOPPED"
            st.toast(f"Simulation reached its {MAX_SIMULATION_STEPS}-step limit and stopped.")
        else:
            try:
                response = api_client.step_simulation()
                if response.get("success"):
                    st.session_state.latest_response = response
                    st.session_state.step_count += 1
                    push_history(response.get("metrics", {}) or {}, response.get("decision", {}) or {})
                    st.session_state.error_message = None
                else:
                    st.session_state.error_message = response.get("message", "Simulation step failed.")
            except Exception as exc:
                st.session_state.error_message = f"Simulation error: {exc}"
                st.session_state.sim_status = "STOPPED"

    main_col, right_col = st.columns([3, 1], gap="medium")

    with main_col:
        render_kpi_cards()
        st.write("")
        render_map()
        st.write("")
        render_charts()

    with right_col:
        render_ai_panel()


live_section()