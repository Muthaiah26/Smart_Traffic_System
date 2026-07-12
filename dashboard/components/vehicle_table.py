import streamlit as st
import pandas as pd


def render_vehicle_table(response):

    st.subheader("🚗 Live Vehicles")

    df = pd.DataFrame(response["vehicles"])

    st.dataframe(
        df,
        use_container_width=True
    )