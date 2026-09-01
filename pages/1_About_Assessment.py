"""
1_About_Assessment.py
-----------------------
Explains what the assessment does, what it does NOT do, and how privacy
and data handling work. Also folds in the "About the Technology" content
requested in the spec, kept on one page for simplicity in this MVP.
"""

import streamlit as st
from utils import config

st.set_page_config(page_title=f"About | {config.APP_NAME}", page_icon="ℹ️", layout="wide")

st.title("About the Assessment")

st.markdown(f"""<div class="pv-disclaimer" style="background:#FFF7E6;border-left:5px solid {config.COLOR_WARNING};
padding:0.9rem 1.1rem;border-radius:6px;">⚠️ {config.DISCLAIMER_TEXT}</div>""", unsafe_allow_html=True)

st.write("")
st.subheader("What This Tool Does")
st.markdown("""
- Analyzes video of a selected motor exercise (currently: **Finger Tapping**).
- Detects hand landmarks frame-by-frame using computer vision (MediaPipe).
- Converts landmark movement into objective, numeric measurements: speed,
  amplitude, timing variability, and change in performance over the recording.
- Presents those measurements alongside carefully worded, **non-diagnostic**
  interpretive statements.
""")

st.subheader("What This Tool Does NOT Do")
st.markdown("""
- It does **not** diagnose Parkinson's disease or any other condition.
- It does **not** state that you do or do not have a medical condition.
- It does **not** use a clinically validated predictive model in this version —
  see the "AI / Machine Learning" section below.
""")

st.divider()
st.subheader("How the Assessment Works")

workflow_cols = st.columns(6)
steps = [
    ("🎯", "Choose a Task"),
    ("📋", "Read Instructions"),
    ("🎥", "Record or Upload"),
    ("✋", "Landmark Detection"),
    ("📈", "Feature Extraction"),
    ("📊", "View Dashboard"),
]
for col, (icon, label) in zip(workflow_cols, steps):
    with col:
        st.markdown(f"<div style='text-align:center;font-size:1.6rem;'>{icon}</div>"
                     f"<div style='text-align:center;font-size:0.8rem;'>{label}</div>",
                     unsafe_allow_html=True)

st.divider()

# ---------------------------------------------------------------------------
# About the technology
# ---------------------------------------------------------------------------
st.subheader("About the Technology")

tech_col1, tech_col2 = st.columns(2)
with tech_col1:
    st.markdown("""
**Computer Vision**
The system detects hand landmarks (fingertips, joints, wrist) from each
frame of your video using Google's MediaPipe Hands model — no video leaves
your analysis session for this step.

**Movement Analysis**
Changes in landmark positions across frames are converted into a
time-series signal (for example, the distance between your thumb tip and
index fingertip).
""")
with tech_col2:
    st.markdown("""
**Feature Extraction**
Signal-processing techniques (smoothing, peak/trough detection) identify
individual movement cycles, from which timing, frequency, amplitude, and
variability are calculated.

**AI Integration (Future)**
The application is architected so that a properly trained and clinically
validated machine-learning model could be integrated later. No such model
is included yet — see below.
""")

st.info(
    "This version does not include a trained disease-classification model. "
    "No accuracy, sensitivity, specificity, or AUC figures are reported "
    "anywhere in this application, because no such model has been validated "
    "for this purpose yet.",
    icon="🤖",
)

st.divider()

# ---------------------------------------------------------------------------
# Privacy
# ---------------------------------------------------------------------------
st.subheader("Privacy & Data Handling")
st.markdown(config.PRIVACY_TEXT)

st.write("")
if st.button("Continue to Start Assessment →", type="primary"):
    st.switch_page("pages/2_Assessment.py")
