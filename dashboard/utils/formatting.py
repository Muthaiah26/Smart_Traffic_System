"""
Formatting helpers
-------------------
Small, dependency-free utilities used across components. Centralizing
these avoids every component re-implementing defensive `.get()` calls
against a backend payload whose exact key set can vary (e.g. the
decision row comes straight from a CSV and its columns are whatever
the Decision Engine produced).
"""

import math

from dashboard.config import COLORS, CONGESTION_COLORS, ALERT_COLORS


def is_missing(value) -> bool:
    """True for None and for pandas/NumPy NaN (which is truthy in plain Python)."""
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return False


def clean(value, default=None):
    """Returns `default` if value is None/NaN, otherwise the value unchanged."""
    return default if is_missing(value) else value


def safe_get(d: dict, key: str, default=None):
    if not isinstance(d, dict):
        return default
    return clean(d.get(key, default), default)


def fmt_number(value, decimals=1, unit=""):
    if is_missing(value):
        return "—"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "—"
    if math.isnan(value):
        return "—"
    if decimals == 0:
        return f"{int(round(value)):,}{unit}"
    return f"{value:,.{decimals}f}{unit}"


def fmt_time(seconds):
    try:
        seconds = float(seconds)
    except (TypeError, ValueError):
        return "00:00:00"
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def level_color(label, kind="congestion"):
    if is_missing(label) or label == "":
        return COLORS["text_muted"]
    key = str(label).strip().upper()
    table = CONGESTION_COLORS if kind == "congestion" else ALERT_COLORS
    return table.get(key, COLORS["accent_blue"])


def badge_html(label, kind="congestion"):
    if is_missing(label) or label == "":
        label = "N/A"
    color = level_color(label, kind)
    return (
        f'<span class="badge" style="background:{color}22;'
        f'color:{color};border:1px solid {color}55;">{label}</span>'
    )


def status_color(status):
    return {
        "RUNNING": COLORS["success"],
        "PAUSED": COLORS["warning"],
        "STOPPED": COLORS["text_muted"],
    }.get(status, COLORS["text_muted"])
