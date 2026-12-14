"""
TMC Live Operator Control Panel
--------------------------------
Intelligent Transportation Systems (ITS) Traffic Management Center (TMC)
Signal Operator Console:
- Live junction & signal controller telemetry
- Reversible mode switching: AI ADAPTIVE, FIXED-TIME, MANUAL, FLASHING AMBER, ALL-RED
- Manual phase forcing with enforced safety interlocks (4s amber + 2s all-red clearance)
- Green phase adjustments (+/- 5s) bounded by legal limits [15s min, 90s max]
- Emergency priority preemption & corridor green-wave trigger
- Real-time incident injection & clearance
- Operator audit trail and AI recommended vs applied comparison
"""

import streamlit as st
from dashboard.config import get_colors
from dashboard.utils.formatting import safe_get, clean, fmt_number
from dashboard.utils import api_client


def render_operator_status():
    """
    Renders high-frequency live status telemetry for the selected junction controller:
    Active Mode, Current Phase, Remaining Countdown, and AI Plan comparison.
    Engineered with zero-flicker solid styling.
    """
    response = st.session_state.latest_response
    traffic_lights = safe_get(response, "traffic_lights", []) or []
    decision = safe_get(response, "decision", {}) or {}

    if not traffic_lights:
        return

    tl_ids = [tl.get("id", "") for tl in traffic_lights]
    cur_selected_tl = st.session_state.get("operator_selected_tl", tl_ids[0])
    if cur_selected_tl not in tl_ids:
        cur_selected_tl = tl_ids[0]

    tl_dict = {tl.get("id"): tl for tl in traffic_lights}
    active_tl = tl_dict.get(cur_selected_tl, traffic_lights[0])

    curr_phase = active_tl.get("phase", 0)
    next_phase = active_tl.get("next_phase", (curr_phase + 1) % 4)
    rem_time = active_tl.get("remaining_duration", 0.0)
    curr_mode = active_tl.get("mode", "AI ADAPTIVE")

    ai_rec_time = clean(decision.get("Recommended_Signal_Time", 50))
    try:
        ai_rec_time = float(ai_rec_time)
    except (TypeError, ValueError):
        ai_rec_time = 50.0

    c = get_colors(st.session_state.get("ui_theme", "dark"))
    st.markdown(
        f"""
        <div class="operator-status-strip" style="margin-top:12px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
                <div>
                    <span style="font-size:10px; text-transform:uppercase; color:{c['text_secondary']}; font-weight:600; letter-spacing:0.5px;">Target Controller</span>
                    <div style="font-size:15px; font-weight:700; color:{c['text_primary']}; font-family:'JetBrains Mono',monospace;">{cur_selected_tl}</div>
                </div>
                <div>
                    <span style="font-size:10px; text-transform:uppercase; color:{c['text_secondary']}; font-weight:600; letter-spacing:0.5px;">Active Mode</span>
                    <div style="font-size:13.5px; font-weight:700; color:{c['success'] if curr_mode=='RL_AGENT' else (c['accent_cyan'] if curr_mode=='AI ADAPTIVE' else (c['warning'] if curr_mode=='MANUAL' else c['danger']))};">
                        {'🧠 ' if curr_mode=='RL_AGENT' else ('⚡ ' if curr_mode=='AI ADAPTIVE' else ('🎮 ' if curr_mode=='MANUAL' else '🛑 '))}{curr_mode}
                    </div>
                </div>
                <div>
                    <span style="font-size:10px; text-transform:uppercase; color:{c['text_secondary']}; font-weight:600; letter-spacing:0.5px;">Phase Transition</span>
                    <div style="font-size:13.5px; font-weight:700; color:{c['text_primary']}; font-family:'JetBrains Mono',monospace;">Phase {curr_phase} &rarr; Phase {next_phase}</div>
                </div>
                <div>
                    <span style="font-size:10px; text-transform:uppercase; color:{c['text_secondary']}; font-weight:600; letter-spacing:0.5px;">Countdown</span>
                    <div style="font-size:16px; font-weight:800; color:{c['accent_cyan']}; font-family:'JetBrains Mono',monospace;">{rem_time:.1f}s</div>
                </div>
                <div>
                    <span style="font-size:10px; text-transform:uppercase; color:{c['text_secondary']}; font-weight:600; letter-spacing:0.5px;">AI Plan vs Actual</span>
                    <div style="font-size:13px; font-weight:600; color:{c['text_secondary']};">
                        Plan: <b style="color:{c['accent_cyan']};">{ai_rec_time:.0f}s</b> | Act: <b style="color:{c['text_primary']};">{rem_time:.0f}s</b>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_operator_controls():
    """
    Renders persistent interactive controls (buttons, selects, audit trail).
    Rendered outside rapid live polling so buttons never flash or lose click state.
    """
    st.markdown(
        '<div class="section-title" style="margin-top:10px;">🚦 TMC Traffic Signal Operator Console & Interventions</div>',
        unsafe_allow_html=True,
    )

    response = st.session_state.latest_response
    traffic_lights = safe_get(response, "traffic_lights", []) or []
    incidents = safe_get(response, "incidents", []) or []
    audit_log = safe_get(response, "audit_log", []) or []

    sim_running = (st.session_state.sim_status == "RUNNING")

    if not traffic_lights:
        c = get_colors(st.session_state.get("ui_theme", "dark"))
        st.markdown(
            f'<div style="background:{c["bg_panel"]}; border:1px solid {c["border"]}; border-radius:12px; padding:14px; color:{c["text_secondary"]}; font-size:12.5px; text-align:center;">'
            'TMC Operator Console is standby. Start simulation to inspect live junction controllers and issue interventions.'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    tl_ids = [tl.get("id", "") for tl in traffic_lights]
    cur_selected_tl = st.session_state.get("operator_selected_tl", tl_ids[0])
    if cur_selected_tl not in tl_ids:
        cur_selected_tl = tl_ids[0]

    tl_dict = {tl.get("id"): tl for tl in traffic_lights}
    active_tl = tl_dict.get(cur_selected_tl, traffic_lights[0])
    active_mode = active_tl.get("mode", "AI ADAPTIVE")

    # ── 3-COLUMN STRUCTURED TMC COMMAND CONSOLE ───────────────────────
    c_mode, c_phase, c_dispatch = st.columns([1.25, 1.35, 1.0], gap="medium")

    with c_mode:
        with st.container(border=True):
            st.markdown(
                f'<div class="operator-card-header"><span>🎮 Controller & Signal Mode</span>'
                f'<span style="font-family:\'JetBrains Mono\',monospace;">{cur_selected_tl}</span></div>',
                unsafe_allow_html=True,
            )
            selected = st.selectbox(
                "Target Signal Controller",
                tl_ids,
                index=tl_ids.index(cur_selected_tl) if cur_selected_tl in tl_ids else 0,
                key="operator_tl_selector",
                label_visibility="collapsed",
            )
            st.session_state["operator_selected_tl"] = selected

            r1_c1, r1_c2, r1_c3 = st.columns(3)
            r2_c1, r2_c2, r2_c3 = st.columns(3)

            modes_grid = [
                (r1_c1, "⚡ AI Adaptive", "AI ADAPTIVE", "Switched to AI ADAPTIVE mode."),
                (r1_c2, "🧠 RL Agent", "RL_AGENT", "Switched to RL_AGENT mode."),
                (r1_c3, "⏱ Fixed-Time", "FIXED-TIME", "Switched to FIXED-TIME mode."),
                (r2_c1, "🎮 Manual", "MANUAL", "Switched to MANUAL mode (120s auto-expiry)."),
                (r2_c2, "⚠️ Flashing", "FLASHING AMBER", "Caution: Flashing amber active."),
                (r2_c3, "🛑 All-Red", "ALL-RED", "Emergency: All-Red Hold engaged."),
            ]
            for col_slot, btn_label, mode_key, toast_msg in modes_grid:
                btn_type = "primary" if active_mode == mode_key else "secondary"
                if col_slot.button(btn_label, type=btn_type, use_container_width=True, disabled=not sim_running):
                    api_client.set_signal_mode(selected, mode_key)
                    st.session_state["signal_mode"] = mode_key
                    st.toast(toast_msg)

    with c_phase:
        with st.container(border=True):
            st.markdown(
                '<div class="operator-card-header"><span>⏱ Phase Timing & Safety Interlocks</span>'
                '<span>INTERLOCKED</span></div>',
                unsafe_allow_html=True,
            )
            p_r1_c1, p_r1_c2 = st.columns(2)
            with p_r1_c1:
                if st.button("➕ Extend Green (+5s)", use_container_width=True, disabled=not sim_running):
                    res = api_client.extend_green(selected, 5.0)
                    st.toast(f"✅ {res.get('message')}") if res.get("success") else st.warning(res.get("message"))
            with p_r1_c2:
                if st.button("➖ Shorten Green (-5s)", use_container_width=True, disabled=not sim_running):
                    res = api_client.extend_green(selected, -5.0)
                    st.toast(f"✅ {res.get('message')}") if res.get("success") else st.warning(res.get("message"))

            p_r2_c1, p_r2_c2, p_r2_c3 = st.columns([1.0, 1.1, 1.0])
            with p_r2_c1:
                target_phase_select = st.selectbox(
                    "Force Phase",
                    options=[0, 1, 2, 3],
                    format_func=lambda p: f"Phase {p}",
                    label_visibility="collapsed",
                    key="force_phase_select",
                )
            with p_r2_c2:
                if st.button("▶ Force Phase", use_container_width=True, disabled=not sim_running):
                    res = api_client.force_phase(selected, target_phase_select)
                    st.toast(f"🛡 {res.get('message')}") if res.get("success") else st.warning(res.get("message"))
            with p_r2_c3:
                if st.button("↩ Release AI", use_container_width=True, disabled=not sim_running):
                    res = api_client.release_control(selected)
                    st.session_state["signal_mode"] = "AI ADAPTIVE"
                    st.toast(res.get("message", "Control released back to AI."))

            st.markdown(
                '<div class="safety-pill">Bounds: Min 15s • Max 90s • Amber 4s • All-Red 2s • Expiry 120s</div>',
                unsafe_allow_html=True,
            )

    with c_dispatch:
        with st.container(border=True):
            st.markdown(
                '<div class="operator-card-header"><span>🚨 Emergency & Incidents</span>'
                f'<span>{len(incidents)} ACTIVE</span></div>',
                unsafe_allow_html=True,
            )
            d_r1_c1, d_r1_c2 = st.columns(2)
            with d_r1_c1:
                if st.button("🚑 Ambulance", use_container_width=True, disabled=not sim_running):
                    if api_client.inject_emergency_vehicle("ambulance"):
                        st.toast("🚑 Priority Ambulance dispatched!")
            with d_r1_c2:
                if st.button("🚒 Fire Engine", use_container_width=True, disabled=not sim_running):
                    if api_client.inject_emergency_vehicle("fire_engine"):
                        st.toast("🚒 Fire Engine dispatched!")

            if st.button("🚨 Emergency Green Wave", use_container_width=True, disabled=not sim_running):
                res = api_client.trigger_preemption(selected)
                st.toast(f"🚨 {res.get('message')}") if res.get("success") else st.warning(res.get("message"))

            if incidents:
                if st.button("✅ Clear Roadway Incident", type="primary", use_container_width=True, disabled=not sim_running):
                    res = api_client.clear_incident()
                    st.toast(res.get("message", "Incident cleared."))
            else:
                if st.button("⚠️ Inject Stalled Vehicle", use_container_width=True, disabled=not sim_running):
                    api_client.inject_incident(duration=90)
                    st.toast("⚠️ Lane choke injected! AI diversion advisory engaged.")

    # ── OPERATOR AUDIT TRAIL ──────────────────────────────────────
    with st.expander("📋 TMC Command Audit Trail & Interlock Event Log", expanded=False):
        if audit_log:
            c = get_colors(st.session_state.get("ui_theme", "dark"))
            log_entries = list(reversed(audit_log[-12:]))
            for item in log_entries:
                t = item.get("time", 0.0)
                evt = item.get("event", "")
                sev = item.get("severity", "INFO")
                color = c["success"] if sev == "INFO" else (c["warning"] if sev == "WARNING" else c["danger"])
                st.markdown(
                    f"<div style='font-family:\"JetBrains Mono\",monospace; font-size:11.5px; padding:3px 0; border-bottom:1px solid {c['border']};'>"
                    f"<span style='color:{c['text_secondary']};'>T+{t:.1f}s</span> &nbsp; "
                    f"<span style='color:{color}; font-weight:700;'>[{sev}]</span> &nbsp; "
                    f"<span style='color:{c['text_primary']};'>{evt}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.caption("No manual operator interventions logged in this session.")


def render_operator_panel():
    """Renders both status and controls together (for backward compatibility)."""
    render_operator_status()
    render_operator_controls()
