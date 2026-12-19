import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from dashboard.charts import show_dashboard
from dashboard.heatmap import show_heatmap

st.set_page_config(page_title="EcoTwin | Pollution Monitor", page_icon="", layout="wide")

st.title("EcoTwin – Pollution Monitoring")
st.write("A starter module for viewing pollution levels across a simulated city grid.")

data_path = Path(__file__).parent / "data" / "pollution_data.csv"
df = pd.read_csv(data_path)
show_dashboard(df)
show_heatmap(df)

st.subheader("City pollution overview")
c1, c2, c3 = st.columns(3)
c1.metric("Grid locations", len(df))
c2.metric("Average pollution", f"{df['pollution'].mean():.1f}")
c3.metric("Highest pollution", f"{df['pollution'].max():.1f}")

fig = px.density_heatmap(
    df, x="x", y="y", z="pollution",
    histfunc="avg", nbinsx=5, nbinsy=5,
    color_continuous_scale="YlOrRd",
    title="Pollution heatmap (higher values = more pollution)"
)
fig.update_layout(xaxis_title="City grid X", yaxis_title="City grid Y")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Pollution readings")
st.dataframe(df, use_container_width=True)

st.caption("Demo data only. Replace data/pollution_data.csv with your team's approved simulation output.")
