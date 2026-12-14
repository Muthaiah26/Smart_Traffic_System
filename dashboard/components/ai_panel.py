"""
AI Recommendation Panel (Flicker-Free Live ITS Engine)
------------------------------------------------------
Renders live predictive AI traffic decisions:
- Priority Level & Alert Status
- Real-time flow prediction and risk scoring
- Emergency vehicle preemption routing recommendations
- Natural language operator explanation
Engineered with zero-flicker DOM caching so only values update smoothly.
"""

import streamlit as st
from dashboard.config import get_colors
from dashboard.utils.formatting import badge_html, fmt_number, safe_get, clean


def render_ai_panel():
    c = get_colors(st.session_state.get("ui_theme", "dark"))
    response = st.session_state.latest_response
    decision = safe_get(response, "decision", {}) or {}

    if not decision:
        st.markdown(
            f"""
            <div class="ai-panel-container">
                <div class="section-title" style="margin-top:0;margin-bottom:12px;">AI Recommendation</div>
                <div style="font-size:12.5px;color:{c['text_secondary']};padding:8px 0;">
                    ⚡ Awaiting live simulation & signal telemetry…
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    priority = clean(decision.get("Priority_Level"), "N/A")
    alert = clean(decision.get("Alert_Level"), "N/A")
    risk = clean(decision.get("Risk_Score"))
    emergency = clean(decision.get("Emergency_Response"), "None")
    route = clean(decision.get("Route_Recommendation"), "N/A")
    explanation = clean(decision.get("AI_Explanation"))
    predicted_flow = clean(decision.get("Predicted_Flow"))
    congestion = clean(decision.get("Predicted_Congestion"), "N/A")

    flow_str = fmt_number(predicted_flow, 1) if predicted_flow is not None else "—"
    risk_str = fmt_number(risk, 2) if risk is not None else "—"
    emerg_str = emergency if emergency else "None"
    route_str = route if route else "N/A"

    rl_info = decision.get("rl", {}) if isinstance(decision, dict) else {}
    rl_action = rl_info.get("action", None)
    rl_conf = float(rl_info.get("confidence", 0.0) or 0.0)
    rl_val = float(rl_info.get("value_estimate", 0.0) or 0.0)
    rl_fallback = rl_info.get("fallback_active", True)

    if rl_fallback:
        rl_status_badge = f'<span style="color:{c["warning"]};font-size:11px;font-weight:700;">Standby / AI Fallback</span>'
        conf_pct = 0.0
    else:
        conf_pct = max(0.0, min(100.0, rl_conf * 100.0))
        rl_status_badge = f'<span style="color:{c["success"]};font-size:12px;font-weight:700;">Phase {rl_action} ({conf_pct:.0f}%)</span>'

    exp_html = (
        f'<div class="ai-explanation" style="margin-top:12px;">💡 {explanation}</div>'
        if explanation
        else ""
    )

    rl_card_html = f"""
    <div class="ai-panel-container" style="margin-top:12px;">
        <div class="section-title" style="margin-top:0;margin-bottom:10px;">PPO RL Policy Telemetry</div>
        <div class="ai-row">
            <span class="ai-row-label">Policy Status</span>
            <span class="ai-row-value">{'Standby' if rl_fallback else 'Active (PPO)'}</span>
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Target Phase</span>
            <span class="ai-row-value">{'—' if rl_action is None else f'Phase {rl_action}'}</span>
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Critic Value Est.</span>
            <span class="ai-row-value">{rl_val:+.2f}</span>
        </div>
        <div style="margin-top:8px;">
            <div style="display:flex;justify-content:space-between;font-size:11px;color:{c['text_secondary']};">
                <span>Action Confidence</span>
                <span style="font-family:'JetBrains Mono',monospace;font-weight:700;color:{c['text_primary']};">{conf_pct:.1f}%</span>
            </div>
            <div class="rl-meter-track">
                <div class="rl-meter-fill" style="width:{conf_pct:.1f}%;"></div>
            </div>
        </div>
    </div>
    """

    panel_html = f"""
    <div class="ai-panel-container">
        <div class="section-title" style="margin-top:0;margin-bottom:12px;">AI & RL Recommendation</div>
        <div class="ai-row">
            <span class="ai-row-label">RL Agent Target</span>
            <span class="ai-row-value">{rl_status_badge}</span>
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Priority Level</span>
            {badge_html(priority, "alert")}
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Alert Level</span>
            {badge_html(alert, "alert")}
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Predicted Congestion</span>
            {badge_html(congestion, "congestion")}
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Predicted Flow</span>
            <span class="ai-row-value">{flow_str}</span>
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Risk Score</span>
            <span class="ai-row-value">{risk_str}</span>
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Emergency Response</span>
            <span class="ai-row-value">{emerg_str}</span>
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Route Recommendation</span>
            <span class="ai-row-value">{route_str}</span>
        </div>
        {exp_html}
    </div>
    {rl_card_html}
    """

    st.markdown(panel_html, unsafe_allow_html=True)
