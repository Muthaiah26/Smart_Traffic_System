import streamlit as st


def render_ai_panel(response):

    decision = response["decision"]

    st.subheader("🤖 AI Recommendation")

    st.info(decision["AI_Explanation"])

    c1, c2 = st.columns(2)

    c1.write(
        f"Priority : {decision['Priority_Level']}"
    )

    c1.write(
        f"Alert : {decision['Alert_Level']}"
    )

    c2.write(
        f"Delay : {decision['Estimated_Delay_Min']} min"
    )

    c2.write(
        f"Route : {decision['Route_Recommendation']}"
    )