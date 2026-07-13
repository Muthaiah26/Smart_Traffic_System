import streamlit as st

from dashboard.utils.formatting import badge_html, fmt_number, safe_get, clean


def render_ai_panel():
    st.markdown('<div class="section-title">AI Recommendation</div>', unsafe_allow_html=True)

    response = st.session_state.latest_response
    decision = safe_get(response, "decision", {}) or {}

    if not decision:
        st.markdown(
            '<div class="glass-panel">Awaiting simulation data…</div>',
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

    rows_html = f"""
    <div class="glass-panel">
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
            <span class="ai-row-value">{fmt_number(predicted_flow, 1) if predicted_flow is not None else "—"}</span>
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Risk Score</span>
            <span class="ai-row-value">{fmt_number(risk, 2) if risk is not None else "—"}</span>
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Emergency Response</span>
            <span class="ai-row-value">{emergency if emergency else "None"}</span>
        </div>
        <div class="ai-row">
            <span class="ai-row-label">Route Recommendation</span>
            <span class="ai-row-value">{route if route else "N/A"}</span>
        </div>
    </div>
    """
    st.markdown(rows_html, unsafe_allow_html=True)

    if explanation:
        st.markdown(
            f'<div class="ai-explanation">💡 {explanation}</div>',
            unsafe_allow_html=True,
        )
