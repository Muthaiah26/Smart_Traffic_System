import streamlit as st


def render_sidebar():

    st.sidebar.title("🚦 Traffic Configuration")

    city = st.sidebar.selectbox(
        "City",
        ["Chennai"]
    )

    junction = st.sidebar.selectbox(
        "Junction",
        [
            "Gemini"
        ]
    )

    date = st.sidebar.date_input(
        "Simulation Date"
    )

    time = st.sidebar.time_input(
        "Simulation Time"
    )

    start = st.sidebar.button(
        "▶ Start Simulation",
        use_container_width=True
    )

    stop = st.sidebar.button(
        "⏹ Stop Simulation",
        use_container_width=True
    )

    return city, junction, date, time, start, stop