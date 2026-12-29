import streamlit as st
import plotly.express as px


def show_heatmap(df):

    
   st.subheader("🌍 Pollution Correlation 
   Heatmap")
    numeric_df = df.select_dtypes(
        include="number"
    )

   

    if numeric_df.shape[1] >= 2:
        fig = px.imshow(
            numeric_df.corr(),
            text_auto=True,
            title="Pollution Correlation"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

   else:
        st.info("At least two numerical columns are required.")
