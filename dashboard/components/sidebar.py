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
        '<div class="section-title">Appearance</div>', unsafe_allow_html=True
    )
    curr_theme = st.session_state.get("ui_theme", "dark")
    theme_choice = st.sidebar.radio(
        "Dashboard Theme",
        ["🌙 Dark", "☀️ Light"],
        index=0 if curr_theme == "dark" else 1,
        horizontal=True,
        key="theme_toggle_radio",
        label_visibility="collapsed",
    )
    st.session_state.ui_theme = "light" if "Light" in theme_choice else "dark"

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
        st.sidebar.caption("⚠️ Stop simulation to change network selection.")

    # Time-of-day Scenario Clock
    st.sidebar.markdown(
        '<div class="section-title">Scenario Clock & Environment</div>', unsafe_allow_html=True
    )
    st.sidebar.date_input("Scenario Date", key="sim_date")
    st.sidebar.time_input("Scenario Clock", key="sim_clock")

    # Weather Context
    st.sidebar.checkbox("🌧 Monsoon / Heavy Rain", key="rain_enabled", help="Reduces roadway friction and increases vehicle headway")

    # 3D Visuals & Render Quality
    st.sidebar.markdown(
        '<div class="section-title">3D Visualization Mode</div>', unsafe_allow_html=True
    )
    st.sidebar.radio(
        "Render Quality",
        ["3D Models", "Simple Shapes"],
        index=0 if st.session_state.get("render_quality", "3D Models") == "3D Models" else 1,
        key="render_quality",
        horizontal=True,
        help="Switch between realistic low-poly 3D models (ScenegraphLayer) and lightweight volumetric extruded polygons"
    )

    # Simulation Speed Control (True Real-Time Pacing)
    st.sidebar.markdown(
        '<div class="section-title">Simulation Speed</div>', unsafe_allow_html=True
    )
    speed_options = [0.5, 1.0, 2.0, 5.0]
    speed_labels = {0.5: "0.5x (Slow-mo)", 1.0: "1x (Real-time)", 2.0: "2x", 5.0: "5x (Fast)"}
    curr_speed = float(st.session_state.get("sim_speed", 1.0))
    new_speed = st.sidebar.radio(
        "Playback Rate",
        speed_options,
        index=speed_options.index(curr_speed) if curr_speed in speed_options else 1,
        format_func=lambda x: speed_labels.get(x, f"{x}x"),
        horizontal=True,
        key="sim_speed_radio"
    )
    st.session_state.sim_speed = new_speed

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

    # ITS Live Interventions (Emergency Preemption & Incidents)
    st.sidebar.markdown(
        '<div class="section-title">Scenario Interventions</div>', unsafe_allow_html=True
    )
    with st.sidebar.expander("🚨 ITS Event Injection", expanded=(status == STATUS_RUNNING)):
        int_c1, int_c2 = st.columns(2)
        with int_c1:
            if st.button("🚑 Ambulance", use_container_width=True, disabled=(status != STATUS_RUNNING)):
                res = api_client.inject_emergency_vehicle("ambulance")
                if res:
                    st.toast("🚑 Priority Ambulance Injected! Approaching signal preemption active.")
        with int_c2:
            if st.button("🚒 Fire Engine", use_container_width=True, disabled=(status != STATUS_RUNNING)):
                res = api_client.inject_emergency_vehicle("fire_engine")
                if res:
                    st.toast("🚒 Fire Engine Dispatched! Green wave engaged.")

        if st.button("⚠️ Inject Stalled Vehicle / Incident", use_container_width=True, disabled=(status != STATUS_RUNNING)):
            res = api_client.inject_incident(duration=90)
            if res:
                st.toast("⚠️ Lane Choke Incident Injected! AI Diversion advisory active.")

    st.sidebar.markdown(
        '<div class="section-title">3D Map View Controls</div>', unsafe_allow_html=True
    )
    with st.sidebar.expander("🎮 Camera & 3D Layer Settings", expanded=False):
        current_bearing = st.session_state.get("map_bearing", 20)
        st.slider(
            "Camera Bearing",
            min_value=0,
            max_value=360,
            value=current_bearing,
            step=15,
            key="map_bearing",
        )
        st.selectbox(
            "Vehicle Scale",
            options=["Lane-Fit (1.0x)", "Compact (0.8x)", "Micro (0.6x)", "Enlarged (1.2x)"],
            index=0,
            key="sel_map_scale",
        )
        st.checkbox("Congestion Tint", value=True, key="chk_congest")
        if st.button("📍 Center Junction View", use_container_width=True):
            st.session_state.pop("_map_view_state", None)
            st.rerun()

    st.sidebar.markdown("---")
    _render_legend()

    if st.session_state.error_message:
        st.sidebar.error(st.session_state.error_message)


def _handle_start():
    try:
        with st.spinner("Initializing live traffic snapshot..."):
            api_client.reset_simulation()
            api_client.initialize_simulation(st.session_state.city, st.session_state.junction, use_warmstart=True)
            api_client.start_simulation(use_warmstart=True)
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
        '<div class="section-title">Chennai Vehicle Mix</div>', unsafe_allow_html=True
    )
    legend_items = [
        ("#00E5FF", "Passenger Car (25%)"),
        ("#FFC300", "Auto-Rickshaw (20%)"),
        ("#8B5CF6", "Two-Wheeler / Moto (42%)"),
        ("#F59E0B", "MTC Bus (8%)"),
        ("#EF4444", "Commercial Truck (5%)"),
        ("#FF1E1E", "Emergency Vehicle"),
    ]
    for color, label in legend_items:
        st.sidebar.markdown(
            f'<div class="legend-row"><span class="legend-dot" '
            f'style="background:{color};"></span>{label}</div>',
            unsafe_allow_html=True,
        )
