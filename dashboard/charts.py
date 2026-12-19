
import streamlit as st
import plotly.express as px


def show_dashboard(df):

    st.title("🌱 EcoTwin Dashboard")

    st.subheader("Urban Pollution Monitoring")

    st.write("Pollution Dataset Overview")

    st.dataframe(df, use_container_width=True)

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    if numeric_columns:

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Average Pollution",
                round(df[numeric_columns[0]].mean(), 2)
            )

        with col2:
            st.metric(
                "Maximum Pollution",
                round(df[numeric_columns[0]].max(), 2)
            )

        st.subheader("Pollution Trend")

        fig = px.line(
            df,
            y=numeric_columns[0],
            title="Pollution Level Analysis"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:
        st.warning("No numerical columns found.")
