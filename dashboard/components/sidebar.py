import os
import streamlit as st

from dashboard.config import NETWORKS_DIR, DEFAULT_CITY, DEFAULT_JUNCTION
from dashboard.utils import api_client
from dashboard.utils.session_state import (
    STATUS_RUNNING, STATUS_PAUSED, STATUS_STOPPED, reset_history,
)


def _discover_cities():
    try:
        cities = sorted(
            d for d in os.listdir(NETWORKS_DIR)
            if os.path.isdir(os.path.join(NETWORKS_DIR, d))
        )
        return cities or [DEFAULT_CITY]
    except FileNotFoundError:
        return [DEFAULT_CITY]


def _discover_junctions(city):
    city_dir = os.path.join(NETWORKS_DIR, city)
    try:
        junctions = sorted(
            d for d in os.listdir(city_dir)
            if os.path.isdir(os.path.join(city_dir, d))
        )
        return junctions or [DEFAULT_JUNCTION]
    except FileNotFoundError:
        return [DEFAULT_JUNCTION]


def _on_network_change():
    """Explicitly terminate previous SUMO instance and wipe state upon dropdown change."""
    st.session_state.city = st.session_state.city_select
    st.session_state.junction = st.session_state.junction_select
    
    api_client.reset_simulation()
    reset_history()
    st.session_state.sim_status = STATUS_STOPPED
    st.session_state.error_message = None


def render_sidebar():
    st.sidebar.markdown(
        '<div class="section-title">Network Selection</div>', unsafe_allow_html=True
    )

    locked = st.session_state.sim_status != STATUS_STOPPED

    cities = _discover_cities()
    city_index = cities.index(st.session_state.city) if st.session_state.city in cities else 0
    st.sidebar.selectbox(
        "City", 
        cities, 
        index=city_index, 
        key="city_select", 
        disabled=locked,
        on_change=_on_network_change
    )

    junctions = _discover_junctions(st.session_state.city)
    junction_index = (
        junctions.index(st.session_state.junction) if st.session_state.junction in junctions else 0
    )
    st.sidebar.selectbox(
        "Junction", 
        junctions, 
        index=junction_index, 
        key="junction_select", 
        disabled=locked,
        on_change=_on_network_change
    )

    if locked:
        st.sidebar.caption("⚠️ Stop the simulation to change network selection.")

    st.sidebar.markdown(
        '<div class="section-title">Schedule</div>', unsafe_allow_html=True
    )
    st.sidebar.date_input("Date", key="sim_date")
    st.sidebar.time_input("Time", key="sim_clock")

    st.sidebar.markdown(
        '<div class="section-title">Simulation Control</div>', unsafe_allow_html=True
    )

    col1, col2 = st.sidebar.columns(2)
    col3, col4 = st.sidebar.columns(2)

    status = st.session_state.sim_status

    start_disabled = status == STATUS_RUNNING
    pause_disabled = status != STATUS_RUNNING
    stop_disabled = status == STATUS_STOPPED
    reset_disabled = status == STATUS_RUNNING

    if col1.button("▶ Start", use_container_width=True, disabled=start_disabled):
        _handle_start()

    if col2.button("⏸ Pause", use_container_width=True, disabled=pause_disabled):
        st.session_state.sim_status = STATUS_PAUSED
        st.rerun()

    if col3.button("⏹ Stop", use_container_width=True, disabled=stop_disabled):
        _handle_stop()

    if col4.button("↺ Reset", use_container_width=True, disabled=reset_disabled):
        _handle_reset()

    st.sidebar.markdown("---")
    _render_legend()

    if st.session_state.error_message:
        st.sidebar.error(st.session_state.error_message)





def _handle_start():
    try:
        api_client.reset_simulation()
        api_client.initialize_simulation(st.session_state.city, st.session_state.junction)
        api_client.start_simulation()
        reset_history()
        st.session_state.sim_status = STATUS_RUNNING
        st.session_state.error_message = None
    except Exception as exc:
        st.session_state.error_message = f"Failed to start simulation: {exc}"
        st.session_state.sim_status = STATUS_STOPPED
        api_client.reset_simulation()
    st.rerun()


def _handle_stop():
    try:
        api_client.stop_simulation()
    except Exception as exc:
        st.session_state.error_message = f"Failed to stop simulation cleanly: {exc}"
    st.session_state.sim_status = STATUS_STOPPED
    st.rerun()


def _handle_reset():
    try:
        api_client.reset_simulation()
    except Exception as exc:
        st.session_state.error_message = f"Reset warning: {exc}"
    reset_history()
    st.session_state.sim_status = STATUS_STOPPED
    st.rerun()


def _render_legend():
    st.sidebar.markdown(
        '<div class="section-title">Vehicle Legend</div>', unsafe_allow_html=True
    )
    legend_items = [
        ("#00E5FF", "Passenger Car"),
        ("#F59E0B", "Bus"),
        ("#EF4444", "Truck"),
        ("#8B5CF6", "Motorcycle"),
    ]
    for color, label in legend_items:
        st.sidebar.markdown(
            f'<div class="legend-row"><span class="legend-dot" '
            f'style="background:{color};"></span>{label}</div>',
            unsafe_allow_html=True,
        )