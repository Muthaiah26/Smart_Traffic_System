"""
Live Analytics & Metrics Charts
--------------------------------
High-performance Plotly charts with downsampled geometry and cached figure reuse.
Eliminates browser DOM thrashing to keep the 3D map running at full framerate.
"""

import plotly.graph_objects as go
import streamlit as st

from dashboard.config import get_colors
from dashboard.utils.session_state import STATUS_RUNNING

# Downsample history above this threshold to keep SVG path complexity under 60 vertices
_MAX_PLOT_POINTS = 50


def _base_layout(title: str, colors: dict):
    return dict(
        title=dict(text=title, font=dict(size=12, color=colors["text_secondary"])),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=6, r=6, t=30, b=6),
        height=190,
        font=dict(color=colors["text_secondary"], size=10.5),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=True, gridcolor=colors["grid"], zeroline=False),
        showlegend=False,
        hovermode="x unified",
    )


def _line(x, y, color: str):
    # Downsample points when history grows large to prevent SVG polygon vertex overload
    n = len(x)
    if n > _MAX_PLOT_POINTS:
        step = max(1, n // _MAX_PLOT_POINTS)
        x = x[::step]
        y = y[::step]

    # Clean glowing stroke without heavy SVG fill
    return go.Scatter(
        x=x,
        y=y,
        mode="lines",
        line=dict(color=color, width=2.4),
        hoverinfo="y",
    )


def render_charts():
    theme_mode = st.session_state.get("ui_theme", "dark")
    c = get_colors(theme_mode)
    st.markdown('<div class="section-title">Live Trend Analytics</div>', unsafe_allow_html=True)

    h = st.session_state.history
    if not h.get("time"):
        st.markdown(
            f'<div class="glass-panel" style="font-size:12.5px;color:{c["text_secondary"]};">'
            '📊 Start simulation to begin streaming live trend analytics.'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    step_count = st.session_state.get("step_count", 0)
    sim_status = st.session_state.get("sim_status", "STOPPED")

    # Optimization: Rebuild charts only when new simulation steps arrived or theme changed
    should_rebuild = (
        "_cached_chart_figs" not in st.session_state
        or (step_count != st.session_state.get("_last_chart_step", -1))
        or (theme_mode != st.session_state.get("_last_chart_theme"))
        or (sim_status != STATUS_RUNNING)
    )

    if should_rebuild:
        st.session_state["_last_chart_step"] = step_count
        st.session_state["_last_chart_theme"] = theme_mode
        x = h["time"]

        f1 = go.Figure(_line(x, h["vehicle_count"], c["accent_cyan"]))
        f1.update_layout(**_base_layout("Vehicle Count", c))

        f2 = go.Figure(_line(x, h["average_speed"], c["accent_blue"]))
        f2.update_layout(**_base_layout("Average Speed (m/s)", c))

        f3 = go.Figure(_line(x, h["queue_length"], c["danger"]))
        f3.update_layout(**_base_layout("Queue Length (veh)", c))

        f4 = go.Figure(_line(x, h["stopped_vehicles"], c["warning"]))
        f4.update_layout(**_base_layout("Waiting Vehicles", c))

        f5 = go.Figure(_line(x, h["estimated_delay"], c["accent_violet"]))
        f5.update_layout(**_base_layout("AI Est. Delay (min)", c))

        st.session_state["_cached_chart_figs"] = (f1, f2, f3, f4, f5)

    f1, f2, f3, f4, f5 = st.session_state["_cached_chart_figs"]
    c_opts = {"displayModeBar": False, "staticPlot": False}

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.plotly_chart(f1, use_container_width=True, config=c_opts, key="chart_veh_count")
    with c2:
        st.plotly_chart(f2, use_container_width=True, config=c_opts, key="chart_avg_speed")
    with c3:
        st.plotly_chart(f3, use_container_width=True, config=c_opts, key="chart_queue_len")
    with c4:
        st.plotly_chart(f4, use_container_width=True, config=c_opts, key="chart_wait_veh")
    with c5:
        st.plotly_chart(f5, use_container_width=True, config=c_opts, key="chart_est_delay")
