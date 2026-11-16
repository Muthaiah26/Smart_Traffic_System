import pydeck as pdk
import streamlit as st

from dashboard.utils.formatting import safe_get
from dashboard.utils.icons import build_vehicle_polygon, classify_vehicle_type
from dashboard.config import TRAFFIC_LIGHT_STATE_COLORS, VEHICLE_TYPE_COLORS, COLORS

JUNCTION_CENTROIDS = {
    "gemini": (13.052, 80.250),
    "central": (13.0664, 80.2664),
    "kathipara": (13.0016, 80.1947),
    "saidapet": (13.0181, 80.2169),
}

_DEFAULT_VIEW = pdk.ViewState(latitude=13.052, longitude=80.250, zoom=16.8, pitch=45, bearing=15)

_LAT_RANGE = (-90.0, 90.0)
_LON_RANGE = (-180.0, 180.0)


def render_map():
    st.markdown('<div class="section-title">Live 3D Digital Twin & Traffic Signal Control</div>', unsafe_allow_html=True)

    response = st.session_state.latest_response
    vehicles = safe_get(response, "vehicles", []) or []
    traffic_lights = safe_get(response, "traffic_lights", []) or []

    # Cache last valid frames
    if vehicles:
        st.session_state["_last_valid_vehicles"] = vehicles
    elif st.session_state.get("step_count", 0) == 0:
        st.session_state["_last_valid_vehicles"] = []
        st.session_state.pop("_map_view_state", None)

    if traffic_lights:
        st.session_state["_last_valid_tls"] = traffic_lights

    effective_vehicles = vehicles if vehicles else st.session_state.get("_last_valid_vehicles", [])
    effective_tls = traffic_lights if traffic_lights else st.session_state.get("_last_valid_tls", [])

    # Map Toolbar: Bearing control and Follow Junction focus
    col_c1, col_c2, col_c3 = st.columns([2, 1, 1])
    with col_c1:
        current_bearing = st.session_state.get("_map_bearing", 15)
        st.caption(f"🎮 3D Digital Twin View • Pitch 45° • Bearing {current_bearing}°")
    with col_c2:
        bearing = st.slider("Bearing", min_value=0, max_value=360, value=current_bearing, step=15, key="bearing_slider")
        st.session_state["_map_bearing"] = bearing
    with col_c3:
        if st.button("📍 Follow Junction", use_container_width=True):
            st.session_state.pop("_map_view_state", None)
            st.rerun()

    deck, diag = _build_deck(effective_vehicles, effective_tls, bearing)
    st.pydeck_chart(deck, use_container_width=True, height=530)

    _render_diagnostics(effective_vehicles, diag, response)
    _render_signal_summary(effective_tls)


def _vehicle_color(vtype: str):
    return VEHICLE_TYPE_COLORS.get(vtype, VEHICLE_TYPE_COLORS["default"])


def _is_valid_latlon(lat, lon):
    if lat is None or lon is None:
        return False
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return False
    return (_LAT_RANGE[0] <= lat <= _LAT_RANGE[1]) and (_LON_RANGE[0] <= lon <= _LON_RANGE[1])


def _build_deck(vehicles, traffic_lights, bearing=15):
    """
    Constructs a clean 3D PyDeck view containing:
    1. Vectorized vehicle polygons (heading-aligned, type-colored)
    2. Crisp illuminated traffic signal indicators positioned at approach stop-lines
    3. Live floating signal countdown timers
    """
    diag = {"total": len(vehicles), "valid": 0, "invalid_sample": None}
    layers = []

    lat_sum = lon_sum = 0.0
    valid_count = 0

    # 1. Vehicles
    vehicle_points = []
    for v in vehicles:
        lat, lon = v.get("latitude"), v.get("longitude")
        if not _is_valid_latlon(lat, lon):
            if diag["invalid_sample"] is None:
                diag["invalid_sample"] = {"id": v.get("id"), "latitude": lat, "longitude": lon}
            continue

        lat, lon = float(lat), float(lon)
        vtype = classify_vehicle_type(v.get("type", ""))
        heading = v.get("angle", 0) or 0
        speed_val = round(v.get("speed", 0) or 0, 1)
        road_id = v.get("road", "")
        vid = v.get("id", "")

        vehicle_points.append({
            "position": [lon, lat],
            "polygon": build_vehicle_polygon(lat, lon, heading, vtype),
            "color": _vehicle_color(vtype),
            "id": vid,
            "speed": speed_val,
            "road": road_id,
            "type": vtype.title(),
            "tooltip_html": f"<b>🚗 Vehicle {vid}</b><br/>Type: {vtype.title()}<br/>Speed: {speed_val} m/s<br/>Road: {road_id}",
        })
        lat_sum += lat
        lon_sum += lon
        valid_count += 1

    diag["valid"] = valid_count

    # 2. Traffic Signal Stop-Line Indicators
    signal_markers = []
    signal_glows = []
    signal_countdowns = []
    seen_countdown_clusters = set()

    for tl in traffic_lights:
        heads = tl.get("heads", [])
        tl_id = tl.get("id", "")
        countdown_val = tl.get("remaining_duration", 0)
        is_ai_override = tl.get("is_ai_override", False)
        phase_idx = tl.get("phase", 0)

        try:
            countdown_val = max(0.0, float(countdown_val))
        except (TypeError, ValueError):
            countdown_val = 0.0

        for h in heads:
            lat = h.get("latitude")
            lon = h.get("longitude")
            if not _is_valid_latlon(lat, lon):
                continue

            lat, lon = float(lat), float(lon)
            pos = [lon, lat]
            lat_sum += lat
            lon_sum += lon
            valid_count += 1

            char = h.get("state_char", "o")
            lamp_red = h.get("lamp_red", False)
            lamp_amber = h.get("lamp_amber", False)
            lamp_green = h.get("lamp_green", False)

            if lamp_green:
                fill_color = [34, 197, 94, 255]
                glow_color = [34, 197, 94, 55]
                state_desc = "GREEN (GO)"
            elif lamp_amber:
                fill_color = [245, 158, 11, 255]
                glow_color = [245, 158, 11, 55]
                state_desc = "AMBER (CAUTION)"
            elif lamp_red:
                fill_color = [239, 68, 68, 255]
                glow_color = [239, 68, 68, 55]
                state_desc = "RED (STOP)"
            else:
                fill_color = [100, 110, 125, 180]
                glow_color = [100, 110, 125, 20]
                state_desc = "OFF"

            lane_id = h.get("lane_id", "")
            head_idx = h.get("index", 0)

            # Signal lens glow
            signal_glows.append({
                "position": pos,
                "glow_color": glow_color,
            })

            # High-visibility crisp circular lens
            signal_markers.append({
                "position": pos,
                "fill_color": fill_color,
                "tooltip_html": (
                    f"<b>🚦 Signal {tl_id}</b> [Phase {phase_idx}]<br/>"
                    f"Head #{head_idx} • Lane: {lane_id}<br/>"
                    f"State: <b>{state_desc}</b> ({char})<br/>"
                    f"Time Remaining: <b>{countdown_val:.1f}s</b>"
                    f"{' <span style=\"color:#00E5FF;font-weight:bold;\">[AI ACTIVE]</span>' if is_ai_override else ''}"
                ),
            })

            # Floating Countdown Timer: cluster by position so timers don't overlap
            cluster_key = (tl_id, round(lat, 4), round(lon, 4))
            if cluster_key not in seen_countdown_clusters:
                seen_countdown_clusters.add(cluster_key)
                timer_str = f"AI {countdown_val:.0f}s" if is_ai_override else f"{countdown_val:.0f}s"
                timer_color = [0, 229, 255, 255] if is_ai_override else [255, 255, 255, 230]
                signal_countdowns.append({
                    "position": pos,
                    "text": timer_str,
                    "color": timer_color,
                })

    # Viewport determination
    cur_junc = st.session_state.get("junction", "gemini").lower()
    default_lat, default_lon = JUNCTION_CENTROIDS.get(cur_junc, (13.052, 80.250))

    if "_map_view_state" not in st.session_state:
        c_lat = (lat_sum / valid_count) if valid_count > 0 else default_lat
        c_lon = (lon_sum / valid_count) if valid_count > 0 else default_lon
        st.session_state["_map_view_state"] = {
            "latitude": c_lat,
            "longitude": c_lon,
            "zoom": 16.8,
            "pitch": 45,
            "bearing": bearing,
        }
    else:
        st.session_state["_map_view_state"]["pitch"] = 45
        st.session_state["_map_view_state"]["bearing"] = bearing

    view_state = pdk.ViewState(**st.session_state["_map_view_state"])

    # 1. Subtle vehicle glow for sparse traffic
    if vehicle_points and len(vehicle_points) <= 60:
        layers.append(pdk.Layer(
            "ScatterplotLayer",
            data=vehicle_points,
            get_position="position",
            get_radius=8,
            radius_units=repr("pixels"),
            get_fill_color=[255, 255, 255, 35],
            pickable=False,
        ))

    # 2. Vehicle Polygons
    if vehicle_points:
        layers.append(pdk.Layer(
            "PolygonLayer",
            data=vehicle_points,
            get_polygon="polygon",
            get_fill_color="color",
            get_line_color=[255, 255, 255, 120],
            line_width_min_pixels=1,
            stroked=True,
            filled=True,
            pickable=True,
            auto_highlight=True,
        ))

    # 3. Traffic Signal Glow Halos
    if signal_glows:
        layers.append(pdk.Layer(
            "ScatterplotLayer",
            data=signal_glows,
            get_position="position",
            get_radius=13,
            radius_units=repr("pixels"),
            get_fill_color="glow_color",
            pickable=False,
        ))

    # 4. Traffic Signal Lenses (Crisp, High-Contrast Markers)
    if signal_markers:
        layers.append(pdk.Layer(
            "ScatterplotLayer",
            data=signal_markers,
            get_position="position",
            get_radius=6.5,
            radius_units=repr("pixels"),
            get_fill_color="fill_color",
            get_line_color=[255, 255, 255, 220],
            line_width_min_pixels=1.5,
            stroked=True,
            filled=True,
            pickable=True,
            auto_highlight=True,
        ))

    # 5. Signal Countdown Floating Timer
    if signal_countdowns:
        layers.append(pdk.Layer(
            "TextLayer",
            data=signal_countdowns,
            get_position="position",
            get_text="text",
            get_color="color",
            get_size=11,
            get_pixel_offset=[0, -18],
            get_alignment_baseline=repr("bottom"),
            font_family=repr("'JetBrains Mono', 'Segoe UI', monospace"),
        ))

    tooltip = {
        "html": "{tooltip_html}",
        "style": {
            "backgroundColor": "#111927",
            "color": "#E8EDF5",
            "fontSize": "12px",
            "border": "1px solid rgba(255, 255, 255, 0.12)",
            "borderRadius": "8px",
            "padding": "6px 10px",
            "boxShadow": "0 4px 16px rgba(0,0,0,0.4)",
        },
    }

    deck = pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style="dark",
        tooltip=tooltip,
    )
    return deck, diag


def _render_diagnostics(vehicles, diag, response=None):
    reported_count = safe_get(response, "metrics", {}).get("vehicle_count", 0) if response else 0
    if diag["total"] == 0 and reported_count and reported_count > 0:
        with st.expander(f"⚠️ Map diagnostics: backend reports {reported_count} vehicles, but 0 arrived in vehicles array"):
            st.write("Vehicle list was empty in response. Check api_client.py.")
        return


def _render_signal_summary(traffic_lights):
    """
    Renders clear, accessible traffic signal states and phase telemetry.
    Surfaces controller IDs, active phases, individual lamp colors with tooltips,
    countdown timers, and AI actuation indicators.
    """
    st.markdown(
        '<div class="section-title" style="margin-top:14px;">Traffic Signal States</div>',
        unsafe_allow_html=True,
    )

    if not traffic_lights:
        st.markdown(
            '<div style="font-size:12.5px;color:#8B98AC;padding:12px 16px;background:rgba(17,25,39,0.5);border:1px dashed rgba(255,255,255,0.1);border-radius:8px;">'
            '🚦 Simulation stopped or waiting for signal controller data. Start simulation to observe live signal phases.'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    # Visual legend
    legend_html = (
        '<div style="display:flex;align-items:center;gap:14px;margin-bottom:8px;font-size:11.5px;color:#8B98AC;">'
        '<span style="font-weight:600;text-transform:uppercase;letter-spacing:0.4px;">Signal States:</span>'
        '<span style="display:flex;align-items:center;gap:5px;"><span class="legend-dot" style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#22C55E;box-shadow:0 0 6px rgba(34,197,94,0.6);"></span> Green (Go)</span>'
        '<span style="display:flex;align-items:center;gap:5px;"><span class="legend-dot" style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#F59E0B;box-shadow:0 0 6px rgba(245,158,11,0.6);"></span> Amber (Caution)</span>'
        '<span style="display:flex;align-items:center;gap:5px;"><span class="legend-dot" style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#EF4444;box-shadow:0 0 6px rgba(239,68,68,0.6);"></span> Red (Stop)</span>'
        '</div>'
    )
    st.markdown(legend_html, unsafe_allow_html=True)

    chips = []
    for tl in traffic_lights:
        tl_id = tl.get("id", "")
        state = tl.get("state", "")
        phase = tl.get("phase", 0)
        remaining = tl.get("remaining_duration", 0)
        is_ai = tl.get("is_ai_override", False)

        try:
            remaining = max(0, round(float(remaining), 1))
        except (TypeError, ValueError):
            remaining = 0

        # Build interactive dots for each signal head in this junction
        dots = "".join(
            f'<span class="legend-dot" title="Head #{idx}: \'{ch}\'" style="display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:3px;background: rgb({",".join(map(str, TRAFFIC_LIGHT_STATE_COLORS.get(ch, TRAFFIC_LIGHT_STATE_COLORS["o"])[:3]))});"></span>'
            for idx, ch in enumerate(state)
        )

        ai_badge = (
            f'<span style="background:rgba(0,229,255,0.18); color:#00E5FF; padding:2px 7px; border-radius:4px; font-size:10px; font-weight:700; border:1px solid rgba(0,229,255,0.3);">'
            f'⚡ AI ACTUATED</span>'
            if is_ai else
            f'<span style="background:rgba(255,255,255,0.05); color:#8B98AC; padding:2px 7px; border-radius:4px; font-size:10px; font-weight:600;">'
            f'FIXED-TIME</span>'
        )

        chips.append(
            f'<div class="meta-chip" style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 12px;background:rgba(17,25,39,0.75);border:1px solid rgba(255,255,255,0.08);border-radius:8px;min-width:240px;">'
            f'<div style="display:flex;align-items:center;gap:6px;">'
            f'<span style="font-size:14px;">🚦</span>'
            f'<b style="color:#E8EDF5;font-size:12px;">{tl_id}</b>'
            f'<span style="color:#8B98AC;font-size:11px;">[Phase {phase}]</span>'
            f'</div>'
            f'<div style="display:flex;align-items:center;gap:8px;">'
            f'<div style="display:flex;align-items:center;">{dots}</div>'
            f'<span style="color:#00E5FF;font-weight:700;font-family:\'JetBrains Mono\',monospace;font-size:12px;min-width:32px;text-align:right;">{remaining:.0f}s</span>'
            f'{ai_badge}'
            f'</div>'
            f'</div>'
        )

    st.markdown(
        f'<div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:4px;">{"".join(chips)}</div>',
        unsafe_allow_html=True,
    )
