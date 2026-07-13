"""
API Client
----------
The ONLY module allowed to talk to the backend. It talks exclusively
to `SimulationService` (initialize / start / run_step / stop), exactly
as specified in the project contract:

    Dashboard -> SimulationService -> SimulationController
                 -> TraciController -> SUMO

The dashboard MUST NEVER import TraciController directly, and this
module enforces that boundary. No backend file is imported for
modification — only for use.
"""

import os
import sys

import streamlit as st

from dashboard.config import PROJECT_ROOT

# Make sure the project root (SMART_TRAFFIC_SYSTEM/) is importable so
# `simulation.services.simulation_service` resolves regardless of the
# working directory `streamlit run` was launched from.
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from simulation.services.simulation_service import SimulationService  # noqa: E402


class SimulationUnavailableError(Exception):
    """Raised when the backend service cannot be constructed (e.g. SUMO/TraCI not installed)."""


@st.cache_resource(show_spinner=False)
def _get_service() -> SimulationService:
    """
    One SimulationService instance per Streamlit session process.
    cache_resource ensures the SAME controller/TraCI connection is
    reused across reruns instead of being recreated every 150ms.
    """
    return SimulationService()


def get_service() -> SimulationService:
    try:
        return _get_service()
    except Exception as exc:  # pragma: no cover - defensive
        raise SimulationUnavailableError(str(exc)) from exc


def initialize_simulation(city: str, junction: str):
    """Calls SimulationService.initialize(city, junction)."""
    service = get_service()
    service.initialize(city=city, junction=junction)
    return service


def start_simulation():
    """Calls SimulationService.start()."""
    service = get_service()
    service.start()
    return service


def step_simulation():
    """
    Calls SimulationService.run_step() and returns the standard
    response dict exactly as produced by common/response.py.
    """
    service = get_service()
    return service.run_step()


def stop_simulation():
    """Calls SimulationService.stop()."""
    service = get_service()
    service.stop()
    return service


def reset_simulation():
    """
    Fully tears down the current service so a fresh SimulationService
    (and therefore a fresh SUMO/TraCI process) is created on the next
    initialize() call. This does not alter backend code — it simply
    clears the cached resource and any session state we own.
    """
    try:
        service = _get_service()
        service.stop()
    except Exception:
        pass
    _get_service.clear()
