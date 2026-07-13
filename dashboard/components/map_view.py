import pydeck as pdk
import streamlit as st

from dashboard.utils.formatting import safe_get
from dashboard.utils.icons import build_vehicle_polygon, classify_vehicle_type
from dashboard.config import TRAFFIC_LIGHT_STATE_COLORS, VEHICLE_TYPE_COLORS, COLORS

_DEFAULT_VIEW = pdk.ViewState(latitude=13.0827, longitude=80.2707, zoom=15, pitch=45, bearing=0)


def render_map():
    st.markdown('<div class="section-title">Live Traffic Simulation</div>', unsafe_allow_html=True)

    response = st.session_state.latest_response
    vehicles = safe_get(response, "vehicles", []) or []

    deck = _build_deck(vehicles)
    st.pydeck_chart(deck, use_container_width=True, height=520)

    _render_signal_strip(safe_get(response, "traffic_lights", []) or [])


def _vehicle_color(vtype: str):
    return VEHICLE_TYPE_COLORS.get(vtype, VEHICLE_TYPE_COLORS["default"])


def _build_deck(vehicles):
    if not vehicles:
        return pdk.Deck(layers=[], initial_view_state=_DEFAULT_VIEW, map_style="dark", tooltip=False)

    points = []
    lat_sum = lon_sum = 0.0
    for v in vehicles:
        lat, lon = v.get("latitude"), v.get("longitude")
        if lat is None or lon is None:
            continue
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

    if not points:
        return pdk.Deck(layers=[], initial_view_state=_DEFAULT_VIEW, map_style="dark", tooltip=False)

    center_lat = lat_sum / len(points)
    center_lon = lon_sum / len(points)

    glow_layer = pdk.Layer(
        "ScatterplotLayer",
        data=points,
        get_position="position",
        get_radius=5,
        radius_units="pixels",
        get_fill_color=[0, 229, 255, 45],
        pickable=False,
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
    )

    view_state = pdk.ViewState(
        latitude=center_lat, longitude=center_lon, zoom=17, pitch=45, bearing=0
    )

    tooltip = {
        "html": "<b>{id}</b><br/>Type: {type}<br/>Speed: {speed} m/s<br/>Road: {road}",
        "style": {"backgroundColor": "#111927", "color": "#E8EDF5", "fontSize": "12px"},
    }

    return pdk.Deck(
        layers=[glow_layer, vehicle_layer],
        initial_view_state=view_state,
        map_style="dark",
        tooltip=tooltip,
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
