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

POLL_INTERVAL_MS = 250          # Smooth live 4-10 FPS update loop
MAX_SIMULATION_STEPS = 100000   # Continuous digital twin run
MAX_HISTORY_POINTS = 300        # Rolling window kept for the live charts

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
    "taxi": [250, 204, 21, 235],
    "van": [56, 189, 248, 235],
    "auto": [255, 195, 0, 235],           # Chennai Yellow Auto-rickshaw
    "emergency": [255, 30, 30, 255],      # Emergency Ambulance / Fire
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
