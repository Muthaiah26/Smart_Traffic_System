import streamlit as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulation.services.simulation_service import SimulationService

from components.sidebar import render_sidebar
from components.kpi_cards import render_kpis
from components.ai_panel import render_ai_panel
from components.vehicle_table import render_vehicle_table

st.set_page_config(
    page_title="AI Traffic Management",
    layout="wide"
)

st.title("🚦 AI Smart Traffic Management System")

city, junction, date, time, start, stop = render_sidebar()

if "service" not in st.session_state:
    st.session_state.service = None

if start:

    service = SimulationService()

    service.initialize(
        city.lower(),
        junction.lower()
    )

    service.start()

    st.session_state.service = service

if stop:

    if st.session_state.service:
        st.session_state.service.stop()

        st.session_state.service = None

if st.session_state.service:

    response = st.session_state.service.run_step()

    if response["success"]:

        render_kpis(response)

        render_ai_panel(response)

        render_vehicle_table(response)