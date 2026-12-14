"""
Session State
-------------
Centralizes every st.session_state key the dashboard uses so no
component has to guess whether a key exists yet.
"""

import datetime
import streamlit as st

from dashboard.config import DEFAULT_CITY, DEFAULT_JUNCTION, MAX_HISTORY_POINTS

STATUS_STOPPED = "STOPPED"
STATUS_RUNNING = "RUNNING"
STATUS_PAUSED = "PAUSED"


def init_session_state():
    defaults = {
        "sim_status": STATUS_STOPPED,
        "city": DEFAULT_CITY,
        "junction": DEFAULT_JUNCTION,
        "sim_date": datetime.date.today(),
        "sim_clock": datetime.time(8, 30),  # Default to morning rush 8:30 AM
        "sim_speed": 1,
        "rain_enabled": False,
        "render_quality": "3D Models",
        "ui_theme": "dark",
        "initialized": False,
        "latest_response": None,
        "error_message": None,
        "step_count": 0,
        "audit_log": [],
        "alerts": [],
        "history": {
            "time": [],
            "vehicle_count": [],
            "average_speed": [],
            "moving_vehicles": [],
            "stopped_vehicles": [],
            "queue_length": [],
            "estimated_delay": [],
            "signal_time": [],
        },
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def push_history(metrics: dict, decision: dict):
    """Append one sample to the rolling chart history, trimmed to MAX_HISTORY_POINTS."""
    h = st.session_state.history

    h["time"].append(metrics.get("simulation_time", len(h["time"])))
    h["vehicle_count"].append(metrics.get("vehicle_count", 0))
    h["average_speed"].append(metrics.get("average_speed", 0))
    h["moving_vehicles"].append(metrics.get("moving_vehicles", 0))
    h["stopped_vehicles"].append(metrics.get("stopped_vehicles", 0))
    h["queue_length"].append(metrics.get("stopped_vehicles", 0))

    delay = decision.get("Estimated_Delay_Min", None)
    signal = decision.get("Recommended_Signal_Time", None)
    h["estimated_delay"].append(_safe_float(delay))
    h["signal_time"].append(_safe_float(signal))

    for key in h:
        if len(h[key]) > MAX_HISTORY_POINTS:
            h[key] = h[key][-MAX_HISTORY_POINTS:]


def reset_history():
    for key in st.session_state.history:
        st.session_state.history[key] = []
    st.session_state.step_count = 0
    st.session_state.latest_response = None
    st.session_state["_last_valid_vehicles"] = []
    st.session_state["_last_valid_tls"] = []
    st.session_state.pop("_map_view_state", None)


def _safe_float(value, default=0.0):
    try:
        if value is None:
            return default
        value = float(value)
        return default if value != value else value
    except (TypeError, ValueError):
        return default
