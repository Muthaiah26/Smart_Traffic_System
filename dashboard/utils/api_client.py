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


def initialize_simulation(city: str, junction: str):
    service = get_service()
    service.initialize(city=city, junction=junction)
    return service


def start_simulation():
    service = get_service()
    service.start()
    return service


def step_simulation():
    service = get_service()
    return service.run_step()


def stop_simulation():
    service = get_service()
    service.stop()
    return service


import traci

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