"""
Dashboard Configuration
------------------------
Single source of truth for paths, polling behaviour, color palette and
vehicle/traffic-light styling. Nothing here talks to the simulation
backend directly — it only describes how the frontend should look and
behave.
"""

import os

# ---------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------

DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(DASHBOARD_DIR)          # SMART_TRAFFIC_SYSTEM/
SIMULATION_DIR = os.path.join(PROJECT_ROOT, "simulation")
NETWORKS_DIR = os.path.join(SIMULATION_DIR, "networks")

# ---------------------------------------------------------------------
# Live polling
# ---------------------------------------------------------------------

# run_step() is polled on this cadence while the simulation is RUNNING.
POLL_INTERVAL_MS = 300          # was 700ms as a workaround for the old
                                 # 6-round-trips-per-vehicle bottleneck.
                                 # TraCI subscriptions (see
                                 # traci_controller.py) now fetch every
                                 # vehicle's data in ONE call regardless of
                                 # count, so steps complete much faster and
                                 # a tighter interval is safe again. If you
                                 # still see "Vehicle 'X' is not known" in
                                 # the console after this, raise it back up.

# Bounded run: the simulation auto-stops after this many steps instead of
# running indefinitely. At POLL_INTERVAL_MS=700ms, 300 steps ≈ a few
# minutes of wall-clock demo time -- tune to whatever suits your defense/demo.
# TODO: wire this to a sidebar "Duration" input (see session_state.py) if
# you want it user-adjustable per run rather than a fixed constant.
MAX_SIMULATION_STEPS = 300
MAX_HISTORY_POINTS = 300        # rolling window kept for the live charts

# ---------------------------------------------------------------------
# Brand / Theme
# ---------------------------------------------------------------------

APP_TITLE = "AI Smart Traffic Management System"
APP_SUBTITLE = "Urban Traffic Authority Control Center"

COLORS = {
    "bg_primary": "#070B14",
    "bg_secondary": "#0D1420",
    "bg_panel": "#111927",
    "bg_glass": "rgba(17, 25, 39, 0.65)",
    "border": "rgba(255, 255, 255, 0.08)",
    "border_strong": "rgba(255, 255, 255, 0.14)",
    "text_primary": "#E8EDF5",
    "text_secondary": "#8B98AC",
    "text_muted": "#5A6478",
    "accent_cyan": "#00E5FF",
    "accent_blue": "#3B82F6",
    "accent_violet": "#8B5CF6",
    "success": "#22C55E",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "critical": "#DC2626",
}

CONGESTION_COLORS = {
    "LOW": COLORS["success"],
    "FREE FLOW": COLORS["success"],
    "MODERATE": COLORS["warning"],
    "MEDIUM": COLORS["warning"],
    "HIGH": COLORS["danger"],
    "SEVERE": COLORS["critical"],
    "CRITICAL": COLORS["critical"],
}

ALERT_COLORS = {
    "NORMAL": COLORS["success"],
    "LOW": COLORS["success"],
    "MODERATE": COLORS["warning"],
    "MEDIUM": COLORS["warning"],
    "HIGH": COLORS["danger"],
    "CRITICAL": COLORS["critical"],
}

# ---------------------------------------------------------------------
# Vehicle rendering (map)
# ---------------------------------------------------------------------

# RGBA fill colors per SUMO vehicle type keyword (case-insensitive match).
VEHICLE_TYPE_COLORS = {
    "car": [0, 229, 255, 235],
    "passenger": [0, 229, 255, 235],
    "bus": [245, 158, 11, 235],
    "truck": [239, 68, 68, 235],
    "motorcycle": [168, 85, 247, 235],
    "moto": [168, 85, 247, 235],
    "bike": [34, 197, 94, 235],
    "default": [148, 163, 184, 235],
}

TRAFFIC_LIGHT_STATE_COLORS = {
    "r": [239, 68, 68, 255],
    "y": [245, 158, 11, 255],
    "g": [34, 197, 94, 255],
    "G": [34, 197, 94, 255],
    "u": [148, 163, 184, 255],
    "o": [90, 100, 120, 255],
}

DEFAULT_CITY = "chennai"
DEFAULT_JUNCTION = "gemini"