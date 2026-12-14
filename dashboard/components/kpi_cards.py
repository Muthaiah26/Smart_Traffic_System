"""
Live ITS Traffic KPIs Component
-------------------------------
Compact, high-density traffic telemetry cards for ITS control room operations.
Rendered in a 2-tier balanced grid (5 Flow metrics + 4 Queue/Throughput metrics)
so all values, units, and labels fit comfortably without awkward wrapping.
"""

import streamlit as st

from dashboard.config import get_colors
from dashboard.utils.formatting import fmt_number, level_color, safe_get, clean


def _card_html(label, value, unit="", accent=None, sub=None, colors=None):
    c = colors or get_colors()
    accent = accent or c["accent_cyan"]
    unit_html = f'<span class="kpi-unit">{unit}</span>' if unit else ""
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    return f"""
    <div class="kpi-card" style="--kpi-accent:{accent};">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}{unit_html}</div>
        {sub_html}
    </div>
    """


def render_kpi_cards():
    c = get_colors(st.session_state.get("ui_theme", "dark"))
    response = st.session_state.latest_response
    metrics = safe_get(response, "metrics", {}) or {}
    decision = safe_get(response, "decision", {}) or {}

    vehicle_count = metrics.get("vehicle_count", 0)
    avg_speed_ms = metrics.get("average_speed", 0.0)
    avg_speed_kmh = metrics.get("average_speed_kmh", round(avg_speed_ms * 3.6, 1))
    moving = metrics.get("moving_vehicles", 0)
    stopped = metrics.get("stopped_vehicles", 0)
    stopped_pct = metrics.get("stopped_percent", round((stopped / max(1, vehicle_count)) * 100, 1))

    inflow = metrics.get("inflow_per_minute", 0)
    outflow = metrics.get("outflow_per_minute", 0)

    congestion = clean(decision.get("Predicted_Congestion"), "N/A")
    signal_time = clean(decision.get("Recommended_Signal_Time"))
    delay = clean(decision.get("Estimated_Delay_Min"))

    signal_mode = st.session_state.get("signal_mode", "AI ADAPTIVE")

    # Tier 1: Real-Time Flow & AI Telemetry (5 cards)
    row1 = [
        _card_html(
            "Active Vehicles",
            fmt_number(vehicle_count, 0),
            accent=c["accent_cyan"],
            sub=f"▲ +{inflow}/m &nbsp; ▼ -{outflow}/m",
            colors=c,
        ),
        _card_html(
            "Avg Speed",
            fmt_number(avg_speed_kmh, 1),
            unit=" km/h",
            accent=c["accent_blue"],
            sub=f"{avg_speed_ms:.1f} m/s flow",
            colors=c,
        ),
        _card_html(
            "Congestion",
            congestion,
            accent=level_color(congestion, "congestion"),
            sub="AI Model Index",
            colors=c,
        ),
        _card_html(
            "Signal Time",
            fmt_number(signal_time, 0) if signal_time is not None else "—",
            unit=" s",
            accent=c["accent_violet"],
            sub=signal_mode,
            colors=c,
        ),
        _card_html(
            "Est. Delay",
            fmt_number(delay, 1) if delay is not None else "—",
            unit=" min",
            accent=c["warning"],
            sub="Corridor wait",
            colors=c,
        ),
    ]

    # Tier 2: Queue Dynamics & Network Throughput (4 cards)
    row2 = [
        _card_html(
            "Stopped Ratio",
            f"{stopped_pct:.0f}",
            unit="%",
            accent=c["danger"] if stopped_pct > 35 else c["warning"],
            sub="Queue density",
            colors=c,
        ),
        _card_html(
            "Queue Length",
            fmt_number(stopped, 0),
            accent=c["danger"],
            sub="At Stop Bars",
            colors=c,
        ),
        _card_html(
            "Moving Platoon",
            fmt_number(moving, 0),
            accent=c["success"],
            sub="Free movement",
            colors=c,
        ),
        _card_html(
            "Throughput",
            fmt_number(outflow, 0),
            unit="/min",
            accent=c["accent_cyan"],
            sub="Junction clear",
            colors=c,
        ),
    ]

    kpi_html = f"""
    <div class="section-title" style="margin-top:0;">Live ITS Traffic KPIs</div>
    <div class="kpi-row kpi-row-5">
        {"".join(row1)}
    </div>
    <div class="kpi-row kpi-row-4">
        {"".join(row2)}
    </div>
    """
    st.markdown(kpi_html, unsafe_allow_html=True)
