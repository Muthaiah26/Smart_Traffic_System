import plotly.graph_objects as go
import streamlit as st

from dashboard.config import COLORS


def _base_layout(title):
    return dict(
        title=dict(text=title, font=dict(size=13, color=COLORS["text_secondary"])),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=34, b=8),
        height=220,
        font=dict(color=COLORS["text_secondary"], size=11),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", zeroline=False),
        showlegend=False,
        hovermode="x unified",
    )


def _line(x, y, color):
    return go.Scatter(
        x=x, y=y, mode="lines", line=dict(color=color, width=2.2),
        fill="tozeroy", fillcolor=color.replace(")", ",0.12)").replace("rgb", "rgba"),
    )


def render_charts():
    st.markdown('<div class="section-title">Live Charts</div>', unsafe_allow_html=True)

    h = st.session_state.history
    x = h["time"] if h["time"] else [0]

    if not h["time"]:
        st.markdown(
            '<div class="glass-panel">Start the simulation to begin plotting live metrics.</div>',
            unsafe_allow_html=True,
        )
        return

    c1, c2, c3, c4, c5 = st.columns(5)

    with c1:
        fig = go.Figure(_line(x, h["vehicle_count"], "rgb(0,229,255)"))
        fig.update_layout(**_base_layout("Vehicle Count"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with c2:
        fig = go.Figure(_line(x, h["average_speed"], "rgb(59,130,246)"))
        fig.update_layout(**_base_layout("Average Speed (m/s)"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with c3:
        fig = go.Figure(_line(x, h["queue_length"], "rgb(239,68,68)"))
        fig.update_layout(**_base_layout("Queue Length*"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with c4:
        fig = go.Figure(_line(x, h["stopped_vehicles"], "rgb(245,158,11)"))
        fig.update_layout(**_base_layout("Waiting / Stopped Vehicles"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with c5:
        fig = go.Figure(_line(x, h["estimated_delay"], "rgb(139,92,246)"))
        fig.update_layout(**_base_layout("AI Estimated Delay (min)"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    st.caption(
        "* Queue Length is derived as a proxy from `stopped_vehicles` "
        "(speed < 0.5 m/s) since the backend's metrics engine does not "
        "currently expose a dedicated queue-length field."
    )
