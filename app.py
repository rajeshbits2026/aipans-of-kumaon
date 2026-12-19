import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Aipan of Kumaon | Mamta Tewari",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Static website files are served from /app/ when enableStaticServing is true.
components.iframe(
    "/app/static/index.html",
    height=1250,
    scrolling=True
)
