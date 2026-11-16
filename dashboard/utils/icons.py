"""
Vehicle Shapes & Polygons
--------------------------
Calculates polygon vertices rotated by real heading for high performance PyDeck rendering.
Avoids base64 image atlas parser issues in DeckGL.
"""

import math
import numpy as np

_METERS_PER_DEG_LAT = 111_320.0

# Real-world vehicle dimensions scaled for clear visibility in 3D overview
_VISUAL_SCALE = 3.5

# (shape, length_m, width_m) per classified vehicle type
_SHAPES = {
    "car": ("triangle", 4.2 * _VISUAL_SCALE, 1.8 * _VISUAL_SCALE),
    "auto": ("rect", 2.8 * _VISUAL_SCALE, 1.4 * _VISUAL_SCALE),
    "emergency": ("rect", 5.5 * _VISUAL_SCALE, 2.2 * _VISUAL_SCALE),
    "bus": ("rect", 10.0 * _VISUAL_SCALE, 2.6 * _VISUAL_SCALE),
    "truck": ("rect", 8.0 * _VISUAL_SCALE, 2.6 * _VISUAL_SCALE),
    "motorcycle": ("triangle", 2.0 * _VISUAL_SCALE, 0.9 * _VISUAL_SCALE),
    "default": ("triangle", 3.5 * _VISUAL_SCALE, 1.6 * _VISUAL_SCALE),
}


def classify_vehicle_type(type_id: str) -> str:
    """Maps a raw SUMO vType id to one of our shape keys."""
    if not type_id:
        return "default"
    key = str(type_id).lower()
    if "amb" in key or "emergency" in key or "fire" in key:
        return "emergency"
    if "auto" in key or "rickshaw" in key:
        return "auto"
    if "bus" in key:
        return "bus"
    if "truck" in key or "heavy" in key or "hgv" in key:
        return "truck"
    if "moto" in key or ("bike" in key and "cycle" not in key):
        return "motorcycle"
    if "car" in key or "passenger" in key or "veh" in key:
        return "car"
    return "default"


def _offset_latlon(lat, lon, east_m, north_m):
    dlat = north_m / _METERS_PER_DEG_LAT
    dlon = east_m / (_METERS_PER_DEG_LAT * math.cos(math.radians(lat)) or 1e-9)
    return lat + dlat, lon + dlon


def build_vehicle_polygon(lat, lon, heading_deg, vtype):
    """
    Returns a list of [lon, lat] points forming a small polygon at the
    vehicle's position, oriented so its front points toward heading_deg
    (SUMO convention: 0 = north, clockwise).
    """
    kind, length, width = _SHAPES.get(vtype, _SHAPES["default"])
    h = math.radians(heading_deg or 0.0)
    fwd_e, fwd_n = math.sin(h), math.cos(h)
    right_e, right_n = math.cos(h), -math.sin(h)

    def pt(forward, right):
        east = fwd_e * forward + right_e * right
        north = fwd_n * forward + right_n * right
        plat, plon = _offset_latlon(lat, lon, east, north)
        return [plon, plat]

    if kind == "triangle":
        tip = pt(length / 2, 0)
        base_left = pt(-length / 2, -width / 2)
        base_right = pt(-length / 2, width / 2)
        return [tip, base_right, base_left]

    # rectangle
    front_left = pt(length / 2, -width / 2)
    front_right = pt(length / 2, width / 2)
    back_right = pt(-length / 2, width / 2)
    back_left = pt(-length / 2, -width / 2)
    return [front_left, front_right, back_right, back_left]
