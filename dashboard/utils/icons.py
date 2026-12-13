"""
Vehicle Shapes & 3D Volumetric Polygons
---------------------------------------
Calculates 3D extruded polygon vertices rotated by real TraCI heading.
Optimized for high-FPS PyDeck WebGL rendering without GC pressure.
"""

import math

_METERS_PER_DEG_LAT = 111_320.0

# Real-world metric dimensions (1.0x = strictly lane-accurate to avoid visual collisions)
_VISUAL_SCALE = 1.0

# (shape, length_m, width_m, height_m) strictly calibrated to stay lane-specific
# Lane widths in urban road networks are 3.0m - 3.5m; widths below keep all vehicles lane-centered.
_SHAPES = {
    "car": ("triangle", 4.2 * _VISUAL_SCALE, 1.70 * _VISUAL_SCALE, 1.5),
    "taxi": ("triangle", 4.2 * _VISUAL_SCALE, 1.70 * _VISUAL_SCALE, 1.5),
    "van": ("rect", 4.8 * _VISUAL_SCALE, 1.85 * _VISUAL_SCALE, 1.9),
    "auto": ("rect", 2.8 * _VISUAL_SCALE, 1.35 * _VISUAL_SCALE, 1.7),
    "emergency": ("rect", 5.2 * _VISUAL_SCALE, 1.90 * _VISUAL_SCALE, 2.3),
    "bus": ("rect", 10.5 * _VISUAL_SCALE, 2.35 * _VISUAL_SCALE, 3.0),
    "truck": ("rect", 8.0 * _VISUAL_SCALE, 2.35 * _VISUAL_SCALE, 3.1),
    "motorcycle": ("triangle", 1.9 * _VISUAL_SCALE, 0.75 * _VISUAL_SCALE, 1.3),
    "default": ("triangle", 3.8 * _VISUAL_SCALE, 1.60 * _VISUAL_SCALE, 1.5),
}


def classify_vehicle_type(type_id: str) -> str:
    """Maps a raw SUMO vType id to one of our shape / 3D model keys."""
    if not type_id:
        return "car"
    key = str(type_id).lower()
    if "amb" in key or "emergency" in key or "fire" in key or "police" in key:
        return "emergency"
    if "auto" in key or "rickshaw" in key or "tuk" in key:
        return "auto"
    if "bus" in key or "coach" in key or "mtc" in key:
        return "bus"
    if "truck" in key or "heavy" in key or "hgv" in key or "lorry" in key or "trailer" in key:
        return "truck"
    if "van" in key or "minivan" in key or "suv" in key or "mpv" in key or "delivery" in key:
        return "van"
    if "taxi" in key or "cab" in key:
        return "taxi"
    if "moto" in key or "scooter" in key or "2wheeler" in key or "bike" in key or "cycle" in key:
        return "motorcycle"
    if "car" in key or "passenger" in key or "veh" in key or "sedan" in key:
        return "car"
    return "default"


def get_vehicle_elevation(vtype: str) -> float:
    """Returns extruded 3D height in meters for PyDeck volumetric rendering."""
    return _SHAPES.get(vtype, _SHAPES["default"])[3]


def build_vehicle_polygon(lat, lon, heading_deg, vtype, scale_mult=1.0):
    """
    Returns a list of [lon, lat] points forming a heading-rotated polygon.
    Optimized: computes trigonometric constants once per vehicle.
    """
    kind, length, width, _ = _SHAPES.get(vtype, _SHAPES["default"])
    length = length * float(scale_mult)
    width = width * float(scale_mult)
    h = math.radians(heading_deg or 0.0)
    sin_h, cos_h = math.sin(h), math.cos(h)

    # Conversion factor from meters to lat/lon degrees at this latitude
    cos_lat = math.cos(math.radians(lat)) or 1e-9
    inv_lat_deg = 1.0 / _METERS_PER_DEG_LAT
    inv_lon_deg = 1.0 / (_METERS_PER_DEG_LAT * cos_lat)

    half_len = length * 0.5
    half_wid = width * 0.5

    def _pt(fwd, rgt):
        east = sin_h * fwd + cos_h * rgt
        north = cos_h * fwd - sin_h * rgt
        return [lon + east * inv_lon_deg, lat + north * inv_lat_deg]

    if kind == "triangle":
        return [_pt(half_len, 0), _pt(-half_len, half_wid), _pt(-half_len, -half_wid)]

    return [
        _pt(half_len, -half_wid),
        _pt(half_len, half_wid),
        _pt(-half_len, half_wid),
        _pt(-half_len, -half_wid),
    ]
