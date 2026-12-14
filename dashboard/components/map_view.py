"""
Live 3D Digital Twin & Traffic Signal Control Center
-----------------------------------------------------
High-performance PyDeck 3D visualization for Intelligent Transportation Systems (ITS):
- True Low-Poly 3D Models (ScenegraphLayer) for Cars, Chennai Autos, MTC Buses,
  Trucks, Two-Wheelers, and Emergency Ambulances (served via /app/static/models/*.glb).
- Automatic graceful fallback to volumetric 3D extruded polygons (PolygonLayer).
- Realistic 3D Traffic Signal Infrastructure:
    * Curbside structural mast poles with mast arms (ColumnLayer)
    * Real 3-lamp head housings (Red, Amber, Green lenses + active illumination halo)
    * Painted roadway stop-bars across approach lanes (PathLayer)
    * Real-time approach lane congestion highlights (PathLayer: Free / Dense / Queued)
    * Per-approach countdown HUD with AI / MANUAL tags & stop-bar queue lengths (TextLayer)
- Active Incident Hazard Markers & emergency corridor tracking.
- Memory-optimized columnar payload for buttery-smooth 60 FPS under 1000+ vehicles.
"""

import base64
import math
from pathlib import Path

import pydeck as pdk
import streamlit as st

from dashboard.utils.formatting import safe_get
from dashboard.utils.icons import (
    build_vehicle_polygon,
    classify_vehicle_type,
    get_vehicle_elevation,
)
from dashboard.config import TRAFFIC_LIGHT_STATE_COLORS, VEHICLE_TYPE_COLORS, COLORS, get_colors

JUNCTION_CENTROIDS = {
    "gemini": (13.052, 80.250),
    "central": (13.0664, 80.2664),
    "kathipara": (13.0016, 80.1947),
    "saidapet": (13.0181, 80.2169),
}

_LAT_RANGE = (-90.0, 90.0)
_LON_RANGE = (-180.0, 180.0)
_DEFAULT_PITCH = 52

# Low-poly GLTF 2.0 3D models served via Streamlit static file serving
# (Leading slash required for Deck.gl iframe origin resolution)
MODEL_URLS = {
    "car": "/app/static/models/car.glb",
    "taxi": "/app/static/models/taxi.glb",
    "van": "/app/static/models/van.glb",
    "auto": "/app/static/models/auto.glb",
    "bus": "/app/static/models/bus.glb",
    "truck": "/app/static/models/truck.glb",
    "motorcycle": "/app/static/models/motorcycle.glb",
    "emergency": "/app/static/models/ambulance.glb",
    "default": "/app/static/models/car.glb",
}

# Real-world metric scaling factors calibrated strictly to standard lane width (3.0m - 3.5m).
# Keeps every vehicle centered strictly within its lane boundaries without adjacent-lane collision:
# Car: width ~1.65m, Auto: width ~1.30m, Bus: width ~2.32m, Truck: width ~2.32m, Motorcycle: width ~0.72m, Emergency: width ~1.88m
MODEL_SCALES = {
    "car": 1.10,
    "taxi": 1.10,
    "van": 1.20,
    "auto": 0.88,
    "bus": 1.55,
    "truck": 1.55,
    "motorcycle": 0.85,
    "emergency": 1.25,
    "default": 1.10,
}

# Embed the .glb files directly in the layer spec (base64 data-URI). This removes every
# dependency on Streamlit static serving (enableStaticServing, baseUrlPath, CORS, wrong
# folder) which is the usual reason ScenegraphLayer silently renders nothing.
EMBED_MODELS = True
_MAX_EMBED_BYTES = 400_000
_MODEL_SRC_CACHE = {}


def _model_search_dirs():
    here = Path(__file__).resolve()
    dirs = [p / "static" / "models" for p in [here.parent, *here.parents]]
    dirs += [Path.cwd() / "static" / "models", Path("/app/static/models")]
    seen, out = set(), []
    for d in dirs:
        if d not in seen:
            seen.add(d)
            out.append(d)
    return out


def _get_model_source(vtype: str):
    """
    Returns a loadable `scenegraph` value for a vehicle type, or None when the .glb is
    missing / not a real GLB (HTML 404 page, git-lfs pointer, empty file). None makes the
    caller draw that vehicle type with the extruded-polygon fallback instead of nothing.
    """
    key = vtype if vtype in MODEL_URLS else "default"
    if key in _MODEL_SRC_CACHE:
        return _MODEL_SRC_CACHE[key]

    filename = MODEL_URLS[key].rsplit("/", 1)[-1]
    for d in _model_search_dirs():
        f = d / filename
        try:
            if not f.is_file():
                continue
            raw = f.read_bytes()
        except OSError:
            continue
        if raw[:4] != b"glTF":  # not a binary glTF container
            continue
        if EMBED_MODELS and len(raw) <= _MAX_EMBED_BYTES:
            src = "data:model/gltf-binary;base64," + base64.b64encode(raw).decode("ascii")
        else:
            src = MODEL_URLS[key]
        _MODEL_SRC_CACHE[key] = src  # only successes are cached, so adding files later works
        return src
    return None


def render_map():
    bearing = st.session_state.get("map_bearing", 20)
    mode_label = st.session_state.get("render_quality", "3D Models")
    scale_opt = st.session_state.get("sel_map_scale", "Lane-Fit (1.0x)")
    scale_mult = {
        "Lane-Fit (1.0x)": 1.0,
        "Compact (0.8x)": 0.8,
        "Micro (0.6x)": 0.6,
        "Enlarged (1.2x)": 1.2,
    }.get(scale_opt, 1.0)
    show_congest = st.session_state.get("chk_congest", True)

    c = get_colors(st.session_state.get("ui_theme", "dark"))
    st.markdown(
        f'<div class="section-title" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">'
        f'<span>Live 3D Digital Twin & Traffic Infrastructure</span>'
        f'<span style="font-size:11px; color:{c["text_secondary"]}; font-weight:500; font-family:\'JetBrains Mono\',monospace;">'
        f'Bearing {bearing}° • Pitch {_DEFAULT_PITCH}° • Mode: {mode_label}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    response = st.session_state.latest_response
    vehicles = safe_get(response, "vehicles", []) or []
    traffic_lights = safe_get(response, "traffic_lights", []) or []
    incidents = safe_get(response, "incidents", []) or []

    # Cache last valid frames so map never flickers blank
    if vehicles:
        st.session_state["_last_valid_vehicles"] = vehicles
    elif st.session_state.get("step_count", 0) == 0:
        st.session_state["_last_valid_vehicles"] = []
        st.session_state.pop("_map_view_state", None)

    if traffic_lights:
        st.session_state["_last_valid_tls"] = traffic_lights

    effective_vehicles = vehicles if vehicles else st.session_state.get("_last_valid_vehicles", [])
    effective_tls = traffic_lights if traffic_lights else st.session_state.get("_last_valid_tls", [])

    deck, diag = _build_deck(
        effective_vehicles,
        effective_tls,
        incidents,
        bearing=bearing,
        show_congest=show_congest,
        scale_mult=scale_mult,
    )
    st.pydeck_chart(deck, use_container_width=True, height=560, key="live_3d_traffic_map")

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


def _build_deck(vehicles, traffic_lights, incidents=None, bearing=20, show_congest=True, scale_mult=1.0):
    """
    Constructs an optimized, production-grade 3D PyDeck digital twin:
    1. 3D Low-Poly Vehicles (ScenegraphLayer per type with fallback to PolygonLayer)
    2. Curbside 3D Signal Mast Poles (ColumnLayer)
    3. 3-Lamp Signal Heads (Red/Amber/Green lenses + ambient halos at mast height)
    4. Roadway Stop-Bar Lines (PathLayer across lane)
    5. Approach Lane Congestion Highlight (PathLayer: Free Flow, Dense, Queued)
    6. Floating Digital HUD with Countdown, Mode, and Queue count (TextLayer)
    7. Incident Hazard Markers (ScatterplotLayer)
    """
    diag = {"total": len(vehicles), "valid": 0, "invalid_sample": None, "missing_models": []}
    layers = []

    cur_junc = st.session_state.get("junction", "gemini").lower()
    default_lat, default_lon = JUNCTION_CENTROIDS.get(cur_junc, (13.052, 80.250))

    lat_sum = lon_sum = 0.0
    valid_count = 0

    render_quality = st.session_state.get("render_quality", "3D Models")
    use_3d_models = (render_quality == "3D Models")

    # Grouped vehicle buckets for ScenegraphLayer or PolygonLayer
    v_by_type = {
        "car": [],
        "taxi": [],
        "van": [],
        "auto": [],
        "bus": [],
        "truck": [],
        "motorcycle": [],
        "emergency": [],
        "default": [],
    }
    polygon_fallback_points = []

    for v in vehicles:
        lat, lon = v.get("latitude"), v.get("longitude")
        if not _is_valid_latlon(lat, lon):
            if diag["invalid_sample"] is None:
                diag["invalid_sample"] = {"id": v.get("id"), "latitude": lat, "longitude": lon}
            continue

        lat, lon = float(lat), float(lon)

        # Distance culling: cull distant feeder links beyond 4km to optimize GPU/DOM budget
        if abs(lat - default_lat) > 0.038 or abs(lon - default_lon) > 0.038:
            continue

        vtype = classify_vehicle_type(v.get("type", ""))
        heading = float(v.get("angle", 0) or 0.0)
        speed_ms = round(float(v.get("speed", 0) or 0.0), 1)
        speed_kmh = round(speed_ms * 3.6, 1)
        road_id = str(v.get("road", ""))
        vid = str(v.get("id", ""))

        lat_sum += lat
        lon_sum += lon
        valid_count += 1

        # Orientation: SUMO heading is clockwise from North (0°=N, 90°=E).
        # In Kenney 3D models (+Z front, +Y up), Deck.gl maps +Z to South (180°).
        # Calibrated Deck.gl yaw rotates model along road heading:
        yaw = (540.0 - heading) % 360.0
        v_by_type.setdefault(vtype, []).append({
            "position": [round(lon, 6), round(lat, 6), 0.0],
            "orientation": [0.0, round(yaw, 1), 90.0],
            "color": _vehicle_color(vtype),
            "id": vid,
            "speed_kmh": speed_kmh,
            "road": road_id,
            "type": vtype.title(),
        })

        # Pre-compute volumetric polygon fallback
        elevation = get_vehicle_elevation(vtype)
        polygon_fallback_points.append({
            "position": [lon, lat],
            "vtype": vtype,
            "polygon": build_vehicle_polygon(lat, lon, heading, vtype, scale_mult=scale_mult),
            "color": _vehicle_color(vtype),
            "elevation": elevation,
            "id": vid,
            "speed_kmh": speed_kmh,
            "road": road_id,
            "type": vtype.title(),
        })

    diag["valid"] = valid_count

    # ── 1. VEHICLE RENDERING ─────────────────────────────────────────
    # Per-type fallback: if a model can't be found, only that type drops to polygons.
    poly_types = set()
    if use_3d_models:
        for vt, points in v_by_type.items():
            if not points:
                continue
            src = _get_model_source(vt)
            if src is None:
                poly_types.add(vt)
                diag["missing_models"].append(vt)
                continue
            v_scale = round(MODEL_SCALES.get(vt, MODEL_SCALES["default"]) * scale_mult, 3)
            layers.append(pdk.Layer(
                "ScenegraphLayer",
                id=f"scenegraph-{vt}",
                data=points,
                scenegraph=pdk.types.String(src),
                get_position="position",
                get_orientation="orientation",
                get_color="color",
                size_scale=v_scale,
                size_min_pixels=4,  # never shrink to an invisible speck when zoomed out
                _lighting=pdk.types.String("flat"),
                pickable=True,
                auto_highlight=True,
            ))

    fallback_points = [
        p for p in polygon_fallback_points
        if (not use_3d_models) or p["vtype"] in poly_types
    ]
    if fallback_points:
        layers.append(pdk.Layer(
            "PolygonLayer",
            id="vehicles-polygon",
            data=fallback_points,
            get_polygon="polygon",
            get_fill_color="color",
            get_elevation="elevation",
            elevation_scale=1.5,
            extruded=True,
            get_line_color=[255, 255, 255, 140],
            line_width_min_pixels=1,
            stroked=True,
            filled=True,
            pickable=True,
            auto_highlight=True,
        ))

    # ── 2. TRAFFIC SIGNAL INFRASTRUCTURE & 3-LAMP HEADS ──────────────
    signal_poles = []
    stop_bars = []
    approach_paths = []
    red_lenses = []
    amber_lenses = []
    green_lenses = []
    lens_halos = []
    signal_countdowns = []
    seen_countdown_clusters = set()

    for tl in traffic_lights:
        heads = tl.get("heads", [])
        tl_id = tl.get("id", "")
        countdown_val = tl.get("remaining_duration", 0)
        is_ai = tl.get("is_ai_override", False)
        is_manual = tl.get("is_manual", False)
        tl_mode = tl.get("mode", "AI ADAPTIVE")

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
            head_idx = h.get("index", 0)
            lane_id = str(h.get("lane_id", ""))
            char = h.get("state_char", "o")
            lamp_red = h.get("lamp_red", False)
            lamp_amber = h.get("lamp_amber", False)
            lamp_green = h.get("lamp_green", False)
            queue_len = h.get("queue_length", 0)
            congestion = h.get("congestion", "FREE FLOW")

            # (a) Structural steel mast pole (ColumnLayer)
            signal_poles.append({
                "position": [lon, lat],
                "elevation": 6.5,
            })

            # (b) Painted Stop-Bar on asphalt
            sb = h.get("stop_bar", [])
            if sb and len(sb) == 2:
                stop_bars.append({
                    "path": sb,
                    "color": [255, 255, 255, 230],
                })

            # (c) Approach lane congestion tint (PathLayer)
            app = h.get("approach_path", [])
            if show_congest and app and len(app) == 2:
                if congestion == "QUEUED":
                    c_color = [239, 68, 68, 210]     # Red
                elif congestion == "DENSE":
                    c_color = [245, 158, 11, 190]    # Amber
                else:
                    c_color = [34, 197, 94, 140]     # Green
                approach_paths.append({
                    "path": app,
                    "color": c_color,
                })

            # (d) 3-Lamp Signal Head Geometry:
            # Red lamp at top (Z=6.2m)
            red_color = [239, 68, 68, 255] if lamp_red else [65, 18, 18, 140]
            red_lenses.append({"position": [lon, lat, 6.2], "color": red_color})

            # Amber lamp in middle (Z=5.7m)
            amber_color = [245, 158, 11, 255] if lamp_amber else [65, 45, 12, 140]
            amber_lenses.append({"position": [lon, lat, 5.7], "color": amber_color})

            # Green lamp at bottom (Z=5.2m)
            green_color = [34, 197, 94, 255] if lamp_green else [12, 50, 22, 140]
            green_lenses.append({"position": [lon, lat, 5.2], "color": green_color})

            # Active illuminated glow halo
            if lamp_green:
                lens_halos.append({"position": [lon, lat, 5.2], "halo_color": [34, 197, 94, 65], "radius": 14})
            elif lamp_amber:
                lens_halos.append({"position": [lon, lat, 5.7], "halo_color": [245, 158, 11, 65], "radius": 14})
            elif lamp_red:
                lens_halos.append({"position": [lon, lat, 6.2], "halo_color": [239, 68, 68, 65], "radius": 14})

            # (e) Floating Per-Approach Digital Countdown & Queue HUD (Z=8.6m)
            cluster_key = (tl_id, round(lat, 4), round(lon, 4))
            if cluster_key not in seen_countdown_clusters:
                seen_countdown_clusters.add(cluster_key)

                if tl_mode == "RL_AGENT":
                    tag = "RL"
                    tag_col = [16, 185, 129, 255]  # Emerald green for RL Agent
                elif is_manual or tl_mode == "MANUAL":
                    tag = "MANUAL"
                    tag_col = [245, 158, 11, 255]
                elif is_ai or tl_mode == "AI ADAPTIVE":
                    tag = "AI"
                    tag_col = [0, 229, 255, 255]
                else:
                    tag = "FIXED"
                    tag_col = [200, 210, 225, 220]

                q_sub = f" | Q:{queue_len}" if queue_len > 0 else ""
                hud_text = f"{tag} {countdown_val:.0f}s{q_sub}"

                signal_countdowns.append({
                    "position": [lon, lat, 8.6],
                    "text": hud_text,
                    "color": tag_col,
                })

    # Mast Poles
    if signal_poles:
        layers.append(pdk.Layer(
            "ColumnLayer",
            id="signal-poles",
            data=signal_poles,
            get_position="position",
            get_elevation="elevation",
            radius=0.55,
            disk_resolution=12,
            get_fill_color=[48, 54, 66, 240],
            extruded=True,
            pickable=False,
        ))

    # Painted Roadway Stop Bars (PathLayer)
    if stop_bars:
        layers.append(pdk.Layer(
            "PathLayer",
            id="stop-bars",
            data=stop_bars,
            get_path="path",
            get_color="color",
            width_min_pixels=3,
            pickable=False,
        ))

    # Approach Lane Congestion Highlights (PathLayer)
    if approach_paths:
        layers.append(pdk.Layer(
            "PathLayer",
            id="approach-congestion",
            data=approach_paths,
            get_path="path",
            get_color="color",
            width_min_pixels=4,
            pickable=False,
        ))

    # Ambient Halos around active illuminated lamp
    if lens_halos:
        layers.append(pdk.Layer(
            "ScatterplotLayer",
            id="signal-halos",
            data=lens_halos,
            get_position="position",
            get_radius="radius",
            radius_units=repr("pixels"),
            get_fill_color="halo_color",
            pickable=False,
        ))

    # 3-Lamp Signal Heads (Red, Amber, Green)
    for lens_list, l_id in [(red_lenses, "lamps-red"), (amber_lenses, "lamps-amber"), (green_lenses, "lamps-green")]:
        if lens_list:
            layers.append(pdk.Layer(
                "ScatterplotLayer",
                id=l_id,
                data=lens_list,
                get_position="position",
                get_radius=5.5,
                radius_units=repr("pixels"),
                get_fill_color="color",
                get_line_color=[255, 255, 255, 200],
                line_width_min_pixels=1,
                stroked=True,
                filled=True,
                pickable=False,
            ))

    # Floating Digital HUD
    if signal_countdowns:
        layers.append(pdk.Layer(
            "TextLayer",
            id="signal-countdowns",
            data=signal_countdowns,
            get_position="position",
            get_text="text",
            get_color="color",
            get_size=12,
            get_pixel_offset=[0, -10],
            get_alignment_baseline=repr("bottom"),
            font_family=repr("'JetBrains Mono', 'Segoe UI', monospace"),
            font_weight=repr("bold"),
        ))

    # ── 3. ACTIVE INCIDENT HAZARD MARKERS ────────────────────────────
    if incidents:
        inc_points = []
        for inc in incidents:
            lane_id = inc.get("lane_id", "")
            desc = inc.get("description", "Active Lane Blockage")
            dur = inc.get("duration", 90)
            # Render hazard at center if coords not explicit
            inc_points.append({
                "position": [default_lon + 0.0008, default_lat + 0.0006, 1.0],
                "color": [239, 68, 68, 230],
                "halo_color": [239, 68, 68, 60],
                "tooltip": f"⚠️ <b>INCIDENT</b><br/>{desc}<br/>Duration: {dur}s",
            })
        if inc_points:
            layers.append(pdk.Layer(
                "ScatterplotLayer",
                id="incident-halos",
                data=inc_points,
                get_position="position",
                get_radius=22,
                radius_units=repr("pixels"),
                get_fill_color="halo_color",
                pickable=False,
            ))
            layers.append(pdk.Layer(
                "ScatterplotLayer",
                id="incident-cores",
                data=inc_points,
                get_position="position",
                get_radius=10,
                radius_units=repr("pixels"),
                get_fill_color="color",
                get_line_color=[255, 255, 255, 255],
                line_width_min_pixels=2,
                stroked=True,
                filled=True,
                pickable=True,
            ))

    # Viewport determination
    if "_map_view_state" not in st.session_state:
        c_lat = (lat_sum / valid_count) if valid_count > 0 else default_lat
        c_lon = (lon_sum / valid_count) if valid_count > 0 else default_lon
        st.session_state["_map_view_state"] = {
            "latitude": c_lat,
            "longitude": c_lon,
            "zoom": 17.2,
            "pitch": _DEFAULT_PITCH,
            "bearing": bearing,
        }
    else:
        st.session_state["_map_view_state"]["pitch"] = _DEFAULT_PITCH
        st.session_state["_map_view_state"]["bearing"] = bearing

    view_state = pdk.ViewState(**st.session_state["_map_view_state"])

    theme_mode = st.session_state.get("ui_theme", "dark")
    c = get_colors(theme_mode)
    tooltip = {
        "html": "<b>{type}</b> ({id})<br/>Speed: <b>{speed_kmh} km/h</b><br/>Road: <code>{road}</code>",
        "style": {
            "backgroundColor": c["bg_panel"],
            "color": c["text_primary"],
            "fontSize": "12px",
            "border": f"1px solid {c['border_strong']}",
            "borderRadius": "8px",
            "padding": "7px 12px",
            "boxShadow": c["card_shadow"],
        },
    }

    deck = pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style="light" if theme_mode == "light" else "dark",
        tooltip=tooltip,
    )
    return deck, diag


def _render_diagnostics(vehicles, diag, response=None):
    missing = diag.get("missing_models") or []
    if missing:
        with st.expander(f"⚠️ 3D model files not found for: {', '.join(missing)} (showing polygon fallback)"):
            st.write("Put valid binary .glb files in `static/models/` next to your main Streamlit script:")
            st.code("\n".join(MODEL_URLS[m if m in MODEL_URLS else 'default'].rsplit('/', 1)[-1] for m in missing))
            st.write("Searched:")
            st.code("\n".join(str(d) for d in _model_search_dirs()))
    reported_count = safe_get(response, "metrics", {}).get("vehicle_count", 0) if response else 0
    if diag["total"] == 0 and reported_count and reported_count > 0:
        with st.expander(f"⚠️ Map diagnostics: backend reports {reported_count} vehicles, but 0 arrived in vehicles array"):
            st.write("Vehicle list was empty in response. Check api_client.py.")


def _render_signal_summary(traffic_lights):
    """
    Renders clear, accessible traffic signal states and phase telemetry.
    Surfaces controller IDs, active phases, individual lamp colors with tooltips,
    countdown timers, and AI / MANUAL actuation indicators in a single solid container.
    """
    c = get_colors(st.session_state.get("ui_theme", "dark"))
    if not traffic_lights:
        st.markdown(
            f'<div style="font-size:12.5px;color:{c["text_secondary"]};padding:12px 16px;background:{c["bg_panel"]};border:1px dashed {c["border_strong"]};border-radius:8px;margin-top:10px;">'
            '🚦 Simulation stopped or waiting for signal controller data. Start simulation to observe live signal phases.'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    # Visual legend
    legend_html = (
        f'<div style="display:flex;align-items:center;flex-wrap:wrap;gap:16px;margin-bottom:10px;font-size:12px;color:{c["text_secondary"]};">'
        '<span style="font-weight:600;text-transform:uppercase;letter-spacing:0.4px;">Signal State Legend:</span>'
        '<span style="display:flex;align-items:center;gap:6px;"><span class="legend-dot" style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#22C55E;box-shadow:0 0 8px rgba(34,197,94,0.7);"></span> <b>Green</b> (Flow)</span>'
        '<span style="display:flex;align-items:center;gap:6px;"><span class="legend-dot" style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#F59E0B;box-shadow:0 0 8px rgba(245,158,11,0.7);"></span> <b>Amber</b> (Clearance)</span>'
        '<span style="display:flex;align-items:center;gap:6px;"><span class="legend-dot" style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#EF4444;box-shadow:0 0 8px rgba(239,68,68,0.7);"></span> <b>Red</b> (Hold / Queue)</span>'
        f'<span style="margin-left:auto;font-family:\'JetBrains Mono\',monospace;font-size:11.5px;color:{c["accent_cyan"]};">⚡ AI ADAPTIVE &nbsp;|&nbsp; 🎮 MANUAL OVERRIDE</span>'
        '</div>'
    )

    chips = []
    for tl in traffic_lights:
        tl_id = tl.get("id", "")
        state = tl.get("state", "")
        phase = tl.get("phase", 0)
        remaining = tl.get("remaining_duration", 0)
        is_ai = tl.get("is_ai_override", False)
        is_manual = tl.get("is_manual", False)
        tl_mode = tl.get("mode", "AI ADAPTIVE")

        try:
            remaining = max(0, round(float(remaining), 1))
        except (TypeError, ValueError):
            remaining = 0

        # Movement classification
        has_green = 'G' in state or 'g' in state
        is_yellow = 'y' in state.lower() and not has_green
        if is_yellow:
            phase_type = '<span style="color:#F59E0B;font-size:10.5px;font-weight:700;">[CLEARANCE]</span>'
        elif has_green:
            phase_type = '<span style="color:#22C55E;font-size:10.5px;font-weight:700;">[FLOW]</span>'
        else:
            phase_type = '<span style="color:#EF4444;font-size:10.5px;font-weight:700;">[HOLD]</span>'

        # Build interactive dots for each signal head in this junction
        dots = "".join(
            f'<span class="legend-dot" title="Head #{idx}: \'{ch}\'" style="display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:3px;background: rgb({",".join(map(str, TRAFFIC_LIGHT_STATE_COLORS.get(ch, TRAFFIC_LIGHT_STATE_COLORS["o"])[:3]))});"></span>'
            for idx, ch in enumerate(state)
        )

        if tl_mode == "RL_AGENT":
            mode_badge = (
                f'<span style="background:rgba(16,185,129,0.18); color:#10B981; padding:3px 8px; border-radius:4px; font-size:10px; font-weight:700; border:1px solid rgba(16,185,129,0.35);">'
                f'🧠 RL AGENT</span>'
            )
        elif is_manual or tl_mode == "MANUAL":
            mode_badge = (
                f'<span style="background:rgba(245,158,11,0.18); color:#F59E0B; padding:3px 8px; border-radius:4px; font-size:10px; font-weight:700; border:1px solid rgba(245,158,11,0.35);">'
                f'🎮 MANUAL</span>'
            )
        elif is_ai or tl_mode == "AI ADAPTIVE":
            mode_badge = (
                f'<span style="background:rgba(0,229,255,0.18); color:#00E5FF; padding:3px 8px; border-radius:4px; font-size:10px; font-weight:700; border:1px solid rgba(0,229,255,0.35);">'
                f'⚡ AI ADAPTIVE</span>'
            )
        else:
            mode_badge = (
                f'<span style="background:{c["bg_subtle"]}; color:{c["text_secondary"]}; padding:3px 8px; border-radius:4px; font-size:10px; font-weight:600;">'
                f'{tl_mode}</span>'
            )

        chips.append(
            f'<div class="meta-chip" style="display:flex;align-items:center;justify-content:space-between;gap:14px;padding:9px 14px;background:{c["bg_chip"]};border:1px solid {c["border"]};border-radius:8px;min-width:270px;">'
            f'<div style="display:flex;align-items:center;gap:7px;">'
            f'<span style="font-size:15px;">🚦</span>'
            f'<div>'
            f'<div style="color:{c["text_primary"]};font-size:12px;font-weight:700;">{tl_id}</div>'
            f'<div style="color:{c["text_secondary"]};font-size:11px;">Phase {phase} &nbsp;{phase_type}</div>'
            f'</div>'
            f'</div>'
            f'<div style="display:flex;align-items:center;gap:9px;">'
            f'<div style="display:flex;align-items:center;">{dots}</div>'
            f'<span style="color:{c["accent_cyan"]};font-weight:700;font-family:\'JetBrains Mono\',monospace;font-size:13px;min-width:34px;text-align:right;">{remaining:.0f}s</span>'
            f'{mode_badge}'
            f'</div>'
            f'</div>'
        )

    summary_html = f"""
    <div class="signal-telemetry-container">
        <div class="section-title" style="margin-top:0;margin-bottom:8px;">Traffic Signal Telemetry & Phase State</div>
        {legend_html}
        <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:6px;">{"".join(chips)}</div>
    </div>
    """
    st.markdown(summary_html, unsafe_allow_html=True)