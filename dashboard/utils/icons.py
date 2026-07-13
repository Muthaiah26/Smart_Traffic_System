"""
Vehicle Shapes
--------------
IMPORTANT: an earlier version of this module built a base64 data-URI
PNG icon atlas for PyDeck's IconLayer. Streamlit's DeckGL renderer
(DeckGlJsonChart) runs every layer-prop *string* through a JS
expression parser looking for accessor functions, and chokes on the
"data:image/png;base64,..." string with "Unexpected ':' at character
4" (the colon in "data:"). IconLayer + inline data-URI atlases are
therefore unreliable inside st.pydeck_chart.

Fix: represent each vehicle as a small literal polygon (triangle for
cars/motorcycles, rectangle for buses/trucks) computed in Python and
rotated by the vehicle's real heading. PolygonLayer's `get_polygon`
receives literal per-row coordinate arrays — plain numbers, nothing
that looks like a JS expression — so this renders reliably and still
gives distinct per-type shapes with true angle-based rotation.
"""

import math

_METERS_PER_DEG_LAT = 111_320.0

# (shape, length_m, width_m) per classified vehicle type
_SHAPES = {
    "car": ("triangle", 4.2, 1.8),
    "bus": ("rect", 10.0, 2.6),
    "truck": ("rect", 8.0, 2.6),
    "motorcycle": ("triangle", 2.0, 0.9),
    "default": ("triangle", 3.5, 1.6),
}


def classify_vehicle_type(type_id: str) -> str:
    """Maps a raw SUMO vType id (e.g. 'veh_passenger@0') to one of our shape keys."""
    if not type_id:
        return "default"
    key = str(type_id).lower()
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
    vehicle's position, oriented so its "front" points toward
    `heading_deg` (SUMO convention: 0 = north, clockwise).
    """
    kind, length, width = _SHAPES.get(vtype, _SHAPES["default"])
    h = math.radians(heading_deg or 0.0)
    fwd_e, fwd_n = math.sin(h), math.cos(h)      # forward unit vector (east, north)
    right_e, right_n = math.cos(h), -math.sin(h)  # right-hand unit vector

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

