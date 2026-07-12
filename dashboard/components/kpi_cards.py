import streamlit as st


def render_kpis(response):

    metrics = response["metrics"]

    decision = response["decision"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Vehicles",
        metrics["vehicle_count"]
    )

    c2.metric(
        "Average Speed",
        f"{metrics['average_speed']} m/s"
    )

    c3.metric(
        "Congestion",
        decision["Predicted_Congestion"]
    )

    c4.metric(
        "Signal Time",
        f"{decision['Recommended_Signal_Time']} sec"
    )