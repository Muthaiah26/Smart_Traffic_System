import pydeck as pdk
import streamlit as st

from dashboard.utils.formatting import safe_get
from dashboard.utils.icons import build_vehicle_polygon, classify_vehicle_type
from dashboard.config import TRAFFIC_LIGHT_STATE_COLORS, VEHICLE_TYPE_COLORS, COLORS, POLL_INTERVAL_MS

_DEFAULT_VIEW = pdk.ViewState(latitude=13.0827, longitude=80.2707, zoom=15, pitch=45, bearing=0)

# Loose bounding box sanity check -- real lon/lat only, not raw SUMO net x/y.
_LAT_RANGE = (-90.0, 90.0)
_LON_RANGE = (-180.0, 180.0)


def render_map():
    st.markdown('<div class="section-title">Live Traffic Simulation</div>', unsafe_allow_html=True)

    response = st.session_state.latest_response
    vehicles = safe_get(response, "vehicles", []) or []

    deck, diag = _build_deck(vehicles)
    st.pydeck_chart(deck, use_container_width=True, height=520)

    _render_diagnostics(vehicles, diag)
    _render_signal_strip(safe_get(response, "traffic_lights", []) or [])


def _vehicle_color(vtype: str):
    return VEHICLE_TYPE_COLORS.get(vtype, VEHICLE_TYPE_COLORS["default"])


def _is_valid_latlon(lat, lon):
    if lat is None or lon is None:
        return False
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return False
    if not (_LAT_RANGE[0] <= lat <= _LAT_RANGE[1]):
        return False
    if not (_LON_RANGE[0] <= lon <= _LON_RANGE[1]):
        return False
    return True


def _build_deck(vehicles):
    """
    Returns (deck, diagnostics). diagnostics is a dict describing why
    points were dropped, so render_map() can surface a clear in-app
    warning instead of a silently empty map.
    """
    diag = {"total": len(vehicles), "valid": 0, "invalid_sample": None}

    if not vehicles:
        return pdk.Deck(layers=[], initial_view_state=_DEFAULT_VIEW, map_style="dark", tooltip=False), diag

    points = []
    lat_sum = lon_sum = 0.0

    for v in vehicles:
        lat, lon = v.get("latitude"), v.get("longitude")

        if not _is_valid_latlon(lat, lon):
            if diag["invalid_sample"] is None:
                diag["invalid_sample"] = {"id": v.get("id"), "latitude": lat, "longitude": lon}
            continue

        lat, lon = float(lat), float(lon)
        vtype = classify_vehicle_type(v.get("type", ""))
        heading = v.get("angle", 0) or 0

        points.append({
            "position": [lon, lat],
            "polygon": build_vehicle_polygon(lat, lon, heading, vtype),
            "color": _vehicle_color(vtype),
            "id": v.get("id", ""),
            "speed": round(v.get("speed", 0) or 0, 1),
            "road": v.get("road", ""),
            "type": v.get("type", ""),
        })
        lat_sum += lat
        lon_sum += lon

    diag["valid"] = len(points)

    if not points:
        return pdk.Deck(layers=[], initial_view_state=_DEFAULT_VIEW, map_style="dark", tooltip=False), diag

    center_lat = lat_sum / len(points)
    center_lon = lon_sum / len(points)

    glow_layer = pdk.Layer(
        "ScatterplotLayer",
        data=points,
        get_position="position",
        get_radius=9,
        radius_units="pixels",
        get_fill_color=[0, 229, 255, 90],
        pickable=False,
        transitions={
            "getPosition": {"duration": POLL_INTERVAL_MS, "easing": "linear"},
        },
    )

    vehicle_layer = pdk.Layer(
        "PolygonLayer",
        data=points,
        get_polygon="polygon",
        get_fill_color="color",
        get_line_color=[255, 255, 255, 60],
        line_width_min_pixels=1,
        stroked=True,
        filled=True,
        pickable=True,
        auto_highlight=True,
        transitions={
            "getPolygon": {"duration": POLL_INTERVAL_MS, "easing": "linear"},
        },
    )

    view_state = pdk.ViewState(
        latitude=center_lat, longitude=center_lon, zoom=17, pitch=45, bearing=0
    )

    tooltip = {
        "html": "<b>{id}</b><br/>Type: {type}<br/>Speed: {speed} m/s<br/>Road: {road}",
        "style": {"backgroundColor": "#111927", "color": "#E8EDF5", "fontSize": "12px"},
    }

    deck = pdk.Deck(
        layers=[glow_layer, vehicle_layer],
        initial_view_state=view_state,
        map_style="dark",
        tooltip=tooltip,
    )
    return deck, diag


def _render_diagnostics(vehicles, diag):
    """Surfaces a clear, actionable warning in-app instead of a silent blank map."""
    if diag["total"] == 0:
        return  # nothing to say -- simulation just hasn't produced vehicles yet

    if diag["valid"] == diag["total"]:
        return  # everything rendered fine, stay quiet

    bad = diag["total"] - diag["valid"]
    with st.expander(
        f"⚠️ Map diagnostics: {bad} of {diag['total']} vehicles had invalid coordinates and were skipped",
        expanded=True,
    ):
        st.write(
            "This means `traci.simulation.convertGeo()` is not returning valid "
            "real-world lat/lon for these vehicles. Sample of a skipped vehicle:"
        )
        st.json(diag["invalid_sample"])
        st.markdown(
            "**Most likely cause:** the loaded SUMO network has no real geo-projection "
            "attached (`projParameter=\"!\"` in the `.net.xml`), so `convertGeo()` is "
            "handing back raw network x/y instead of lat/lon. Run `check_network_geo.py` "
            "against your `network.net.xml` to confirm, then rebuild the network with "
            "`netconvert --proj.utm` (or the correct zone for your region)."
        )


def _render_signal_strip(traffic_lights):
    """
    NOTE: TraciController.get_traffic_light_data() returns only
    {id, phase, remaining_duration, state} — no coordinates — so
    signals cannot be geo-plotted on the map without changing the
    backend contract. They are surfaced here as a live status strip
    instead, one indicator per signal head in `state`.
    """
    if not traffic_lights:
        return

    st.markdown(
        '<div class="section-title" style="margin-top:12px;">Traffic Signal States</div>',
        unsafe_allow_html=True,
    )

    chips = []
    for tl in traffic_lights:
        state = tl.get("state", "")
        remaining = tl.get("remaining_duration", 0)
        try:
            remaining = max(0, round(float(remaining), 1))
        except (TypeError, ValueError):
            remaining = 0

        dots = "".join(
            f'<span class="legend-dot" style="background: rgb({",".join(map(str, TRAFFIC_LIGHT_STATE_COLORS.get(ch, TRAFFIC_LIGHT_STATE_COLORS["o"])[:3]))}); margin-right:3px;"></span>'
            for ch in state
        )
        chips.append(
            f'<div class="meta-chip" style="display:flex;align-items:center;gap:6px;">'
            f'<b>{tl.get("id","")}</b>&nbsp;{dots}&nbsp;<span style="color:{COLORS["text_secondary"]}">{remaining}s</span>'
            f"</div>"
        )

    st.markdown(
        f'<div style="display:flex;flex-wrap:wrap;gap:8px;">{"".join(chips)}</div>',
        unsafe_allow_html=True,
    )