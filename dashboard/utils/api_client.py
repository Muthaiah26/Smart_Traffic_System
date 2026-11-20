"""
API Client
"""

import os
import sys
import streamlit as st

from dashboard.config import PROJECT_ROOT

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from simulation.services.simulation_service import SimulationService  # noqa: E402
import traci


class SimulationUnavailableError(Exception):
    """Raised when the backend service cannot be constructed."""


@st.cache_resource(show_spinner=False)
def _get_service() -> SimulationService:
    return SimulationService()


def get_service() -> SimulationService:
    try:
        return _get_service()
    except Exception as exc:
        raise SimulationUnavailableError(str(exc)) from exc


def initialize_simulation(city: str, junction: str, use_warmstart: bool = True):
    service = get_service()
    service.initialize(city=city, junction=junction, use_warmstart=use_warmstart)
    return service


def start_simulation(use_warmstart: bool = True):
    service = get_service()
    service.start(use_warmstart=use_warmstart)
    return service


def step_simulation(num_steps: int = 1, scenario_time=None, rain_flag: int = 0):
    service = get_service()
    return service.run_step(num_steps=num_steps, scenario_time=scenario_time, rain_flag=rain_flag)


def inject_emergency_vehicle(vtype: str = "ambulance"):
    service = get_service()
    return service.inject_emergency_vehicle(vtype=vtype)


def inject_incident(edge_id: str = None, duration: int = 90):
    service = get_service()
    return service.inject_incident(edge_id=edge_id, duration=duration)


def clear_incident(edge_id: str = None):
    service = get_service()
    return service.clear_incident(edge_id=edge_id)


def set_signal_mode(tl_id: str, mode: str):
    service = get_service()
    return service.set_signal_mode(tl_id=tl_id, mode=mode)


def force_phase(tl_id: str, target_phase: int):
    service = get_service()
    return service.force_phase(tl_id=tl_id, target_phase=target_phase)


def extend_green(tl_id: str, delta_seconds: float):
    service = get_service()
    return service.extend_green(tl_id=tl_id, delta_seconds=delta_seconds)


def release_control(tl_id: str):
    service = get_service()
    return service.release_control(tl_id=tl_id)


def trigger_preemption(tl_id: str, approach_lane: str = None):
    service = get_service()
    return service.trigger_preemption(tl_id=tl_id, approach_lane=approach_lane)


def get_audit_log():
    service = get_service()
    return service.get_audit_log()


def stop_simulation():
    service = get_service()
    service.stop()
    return service


def reset_simulation():
    """Tears down backend SUMO/TraCI instance completely."""
    try:
        service = _get_service()
        service.stop()
    except Exception as exc:
        print(f"Error stopping service during reset: {exc}")
    finally:
        try:
            if traci.isLoaded():
                traci.close()
        except Exception:
            pass
        _get_service.clear()
