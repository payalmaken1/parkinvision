"""
app.py
------
Home page / entry point for the ParkinVision Streamlit application.
Run with:  streamlit run app.py
"""

import streamlit as st
from utils import config

st.set_page_config(
    page_title=f"{config.APP_NAME} | Motor Assessment Platform",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Minimal shared styling
# ---------------------------------------------------------------------------
st.markdown(f"""
<style>
.pv-hero {{
    padding: 2.2rem 2rem;
    border-radius: 14px;
    background: linear-gradient(135deg, {config.COLOR_PRIMARY} 0%, {config.COLOR_ACCENT} 100%);
    color: white;
    margin-bottom: 1.5rem;
}}
.pv-hero h1 {{ margin-bottom: 0.2rem; font-size: 2.4rem; }}
.pv-hero p.subtitle {{ font-size: 1.15rem; opacity: 0.95; margin-top: 0; }}
.pv-card {{
    background: {config.COLOR_BG_CARD};
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    height: 100%;
    border: 1px solid #e3e9ec;
}}
.pv-disclaimer {{
    background: #FFF7E6;
    border-left: 5px solid {config.COLOR_WARNING};
    padding: 0.9rem 1.1rem;
    border-radius: 6px;
    font-size: 0.95rem;
}}
.pv-step {{
    text-align: center;
    padding: 0.8rem 0.4rem;
}}
.pv-step .num {{
    display: inline-block;
    width: 34px; height: 34px; line-height: 34px;
    border-radius: 50%;
    background: {config.COLOR_PRIMARY};
    color: white;
    font-weight: 600;
    margin-bottom: 0.4rem;
}}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Hero section
# ---------------------------------------------------------------------------
st.markdown(f"""
<div class="pv-hero">
    <h1>🧠 {config.APP_NAME}</h1>
    <p class="subtitle">{config.APP_SUBTITLE}</p>
    <p style="max-width: 720px;">
        {config.APP_NAME} uses computer vision to analyze selected motor movements
        from video and provide objective measurements related to movement speed,
        amplitude, consistency, and variability.
    </p>
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns([1, 2])
with col1:
    if st.button("🚀 Start Assessment", type="primary", use_container_width=True):
        st.switch_page("pages/2_Assessment.py")
with col2:
    st.page_link("pages/1_About_Assessment.py", label="ℹ️ Learn how the assessment works", icon="ℹ️")

st.markdown(f"""<div class="pv-disclaimer">⚠️ {config.DISCLAIMER_TEXT}</div>""", unsafe_allow_html=True)

st.write("")
st.write("")

# ---------------------------------------------------------------------------
# How it works — visual workflow
# ---------------------------------------------------------------------------
st.subheader("How the Assessment Works")

steps = [
    ("1", "🎯", "Choose a Motor Task"),
    ("2", "📋", "Follow On-Screen Instructions"),
    ("3", "🎥", "Upload Your Video"),
    ("4", "✋", "AI Detects Hand/Body Landmarks"),
    ("5", "📈", "Movement Features Extracted"),
    ("6", "📊", "View Your Motor Assessment Dashboard"),
]

cols = st.columns(len(steps))
for col, (num, icon, label) in zip(cols, steps):
    with col:
        st.markdown(f"""
        <div class="pv-step">
            <div class="num">{num}</div><br>
            <div style="font-size: 1.6rem;">{icon}</div>
            <div style="font-size: 0.85rem; margin-top: 0.3rem;">{label}</div>
        </div>
        """, unsafe_allow_html=True)

st.write("")
st.divider()

# ---------------------------------------------------------------------------
# Available tasks overview
# ---------------------------------------------------------------------------
st.subheader("Available Motor Tasks")

c1, c2, c3, c4 = st.columns(4)
task_cards = [
    (c1, "🖐️ Finger Tapping", "Available now", "Tap thumb and index finger repeatedly. Fully implemented in this version."),
    (c2, "✊ Hand Open/Close", "Coming soon", "Open and close the hand repeatedly. Planned for a future update."),
    (c3, "🔄 Hand Rotation", "Coming soon", "Rotate the hand between two orientations. Planned for a future update."),
    (c4, "🚶 Gait (optional)", "Coming soon", "Experimental full-body walking assessment. Planned for a future update."),
]
for col, title, status, desc in task_cards:
    with col:
        st.markdown(f"""
        <div class="pv-card">
            <b>{title}</b><br>
            <span style="color:{config.COLOR_ACCENT}; font-size:0.8rem; font-weight:600;">{status}</span>
            <p style="font-size:0.85rem; margin-top:0.5rem;">{desc}</p>
        </div>
        """, unsafe_allow_html=True)

st.write("")
st.caption(
    "Navigate using the sidebar, or click 'Start Assessment' above to begin the "
    "Finger Tapping task, which is fully functional in this version."
)
