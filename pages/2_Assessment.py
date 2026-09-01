"""
2_Assessment.py
------------------
Single-page assessment flow: task selection, instructions, video input
(upload OR record-in-browser), analysis, and results — all on one page,
so results appear immediately below without switching pages.

Recording uses a small vanilla-JavaScript widget (browser MediaRecorder
API) instead of streamlit-webrtc: no extra Python packages, nothing to
install, loads instantly, and produces a downloadable video file. After
recording, the user uploads that downloaded file using the same uploader
below — this keeps the reliable, deterministic "upload a file" pipeline
as the single source of truth for analysis, while still letting people
record directly at their computer instead of needing a separate camera app.
"""

import time

import streamlit as st
import streamlit.components.v1 as components

from modules import video_processor, visualization, interpretation, report_generator, feature_extraction as fx
from utils import config, helpers

st.set_page_config(page_title=f"Assessment | {config.APP_NAME}", page_icon="🎥", layout="wide")

st.title("Assessment")
st.markdown(f"""<div class="pv-disclaimer" style="background:#FFF7E6;border-left:5px solid {config.COLOR_WARNING};
padding:0.7rem 1rem;border-radius:6px;font-size:0.9rem;">⚠️ {config.DISCLAIMER_TEXT}</div>""", unsafe_allow_html=True)
st.write("")

# ---------------------------------------------------------------------------
# Step 1: Task selection
# ---------------------------------------------------------------------------
st.subheader("Step 1 — Choose a Motor Task")

task = st.selectbox(
    "Motor task",
    options=[
        "Finger Tapping (available)",
        "Hand Opening and Closing (coming soon)",
        "Hand Rotation (coming soon)",
        "Gait Assessment — optional (coming soon)",
    ],
    label_visibility="collapsed",
)

if task != "Finger Tapping (available)":
    st.warning(
        "This task is planned for a future update and is not yet implemented "
        "in this version. Please select **Finger Tapping** to run a full assessment."
    )
    st.stop()

# ---------------------------------------------------------------------------
# Step 2: Instructions
# ---------------------------------------------------------------------------
st.subheader("Step 2 — Instructions")
st.info(
    "Position **one hand** clearly in front of the camera. Repeatedly tap your "
    "thumb and index finger together and then separate them. Continue the "
    f"movement naturally and consistently for about **{config.TASK_DURATION_SECONDS} seconds**.",
    icon="📋",
)

with st.expander("Tips for a good recording"):
    st.markdown("""
- Make sure your hand is well lit and clearly visible against the background.
- Keep your hand within the camera frame for the whole recording.
- Avoid extremely fast camera motion or a shaky handheld phone.
- A plain background usually improves landmark detection.
""")

st.divider()

# ---------------------------------------------------------------------------
# Step 3: Optional session metadata (useful for research logging)
# ---------------------------------------------------------------------------
st.subheader("Step 3 — Session Details (optional)")
st.caption(
    "If you're collecting data across multiple participants or trials, filling "
    "these in lets each analysis be logged as one row in a downloadable dataset."
)
meta_col1, meta_col2 = st.columns(2)
with meta_col1:
    participant_id = st.text_input("Participant / Session ID", placeholder="e.g. P001, trial-2")
with meta_col2:
    session_note = st.text_input("Note (optional)", placeholder="e.g. left hand, post-medication")

st.divider()

# ---------------------------------------------------------------------------
# Step 4: Video input — Upload or Record
# ---------------------------------------------------------------------------
st.subheader("Step 4 — Provide Your Video")

input_tab_upload, input_tab_record = st.tabs(["📁 Upload a video", "🎥 Record in browser"])

with input_tab_upload:
    uploaded_file = st.file_uploader(
        "Upload a finger-tapping video",
        type=config.ALLOWED_VIDEO_TYPES,
        help=f"Approximately {config.TASK_DURATION_SECONDS} seconds long, hand clearly visible.",
        key="uploader_main",
    )
    if uploaded_file is not None:
        st.video(uploaded_file)

with input_tab_record:
    st.caption(
        "Records directly using your browser's camera — no extra software needed. "
        "When you click **Stop & Download**, the recording downloads to your "
        "computer's Downloads folder. Then switch to the **Upload a video** tab "
        "above and select that downloaded file to analyze it."
    )
    components.html(
        """
        <div style="font-family: sans-serif;">
          <video id="preview" autoplay muted playsinline
                 style="width:100%; max-width:480px; border-radius:10px; background:#000;"></video>
          <div style="margin-top:10px;">
            <button id="startBtn" style="padding:8px 16px; margin-right:8px; border-radius:6px;
                    border:none; background:#2C6E91; color:white; cursor:pointer;">▶ Start Camera</button>
            <button id="recBtn" disabled style="padding:8px 16px; margin-right:8px; border-radius:6px;
                    border:none; background:#E0A526; color:white; cursor:pointer;">⏺ Start Recording</button>
            <button id="stopBtn" disabled style="padding:8px 16px; border-radius:6px;
                    border:none; background:#B33; color:white; cursor:pointer;">⏹ Stop & Download</button>
          </div>
          <p id="status" style="font-size:0.85rem; color:#555; margin-top:8px;"></p>
        </div>
        <script>
        let stream, recorder, chunks = [];
        const video = document.getElementById('preview');
        const startBtn = document.getElementById('startBtn');
        const recBtn = document.getElementById('recBtn');
        const stopBtn = document.getElementById('stopBtn');
        const status = document.getElementById('status');

        startBtn.onclick = async () => {
          try {
            stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
            video.srcObject = stream;
            recBtn.disabled = false;
            startBtn.disabled = true;
            status.innerText = "Camera on. Position your hand, then click Start Recording.";
          } catch (err) {
            status.innerText = "Could not access camera: " + err.message;
          }
        };

        recBtn.onclick = () => {
          chunks = [];
          let mimeType = 'video/webm;codecs=vp9';
          if (!MediaRecorder.isTypeSupported(mimeType)) mimeType = 'video/webm';
          recorder = new MediaRecorder(stream, { mimeType });
          recorder.ondataavailable = e => { if (e.data.size > 0) chunks.push(e.data); };
          recorder.start();
          recBtn.disabled = true;
          stopBtn.disabled = false;
          status.innerText = "Recording... tap thumb and index finger together, then click Stop.";
        };

        stopBtn.onclick = () => {
          recorder.onstop = () => {
            const blob = new Blob(chunks, { type: 'video/webm' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'parkinvision_recording.webm';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            status.innerText = "Downloaded! Now switch to the 'Upload a video' tab and select the downloaded file.";
            stopBtn.disabled = true;
            recBtn.disabled = false;
          };
          recorder.stop();
        };
        </script>
        """,
        height=430,
    )

st.divider()

# ---------------------------------------------------------------------------
# Step 5: Analyze
# ---------------------------------------------------------------------------
st.subheader("Step 5 — Analyze")

video_path = None
if st.session_state.get("uploader_main") is not None:
    video_path = helpers.save_uploaded_file(st.session_state["uploader_main"])

generate_preview = st.checkbox(
    "Generate annotated video preview (shows hand landmarks overlaid — slower)",
    value=False,
    help="Turning this off speeds up analysis noticeably, since it skips re-encoding a preview video.",
)

if video_path:
    validation = helpers.validate_video(video_path)
    for msg in validation["messages"]:
        icon = "✅" if validation["is_valid"] else "⚠️"
        st.write(f"{icon} {msg}")

    if validation["is_valid"]:
        if st.button("🔍 Analyze Recording", type="primary"):
            progress = st.progress(0, text="Detecting hand landmarks (first run also downloads a small model)...")
            result = video_processor.run_finger_tapping_pipeline(
                video_path, generate_annotated_video=generate_preview
            )
            progress.progress(100, text="Done.")
            time.sleep(0.2)
            progress.empty()

            if not result["success"]:
                stage = result.get("stage")
                if stage in ("detection_quality", "analysis"):
                    st.error(f"⚠ {result['message']}")
                else:
                    st.error("⚠ Analysis could not be completed. Please try a different recording.")
                    if "error" in result:
                        st.caption(f"Technical detail: {result['error']}")
            else:
                st.session_state["last_result"] = result
                st.session_state["last_task"] = "Finger Tapping"
                st.session_state["last_participant_id"] = participant_id
                st.session_state["last_session_note"] = session_note
                st.success("Analysis complete — results below ⬇")
    else:
        st.button("🔍 Analyze Recording", disabled=True, help="Fix the issues above before analyzing.")
else:
    st.caption("Provide a video above (upload or record) to enable analysis.")

# ---------------------------------------------------------------------------
# Results — shown inline on this same page, right after analysis
# ---------------------------------------------------------------------------
if "last_result" in st.session_state:
    st.divider()
    st.header("📊 Results")

    result = st.session_state["last_result"]
    analysis = result["analysis"]
    task_name = st.session_state.get("last_task", "Finger Tapping")
    p_id = st.session_state.get("last_participant_id", "")
    s_note = st.session_state.get("last_session_note", "")

    st.subheader("Assessment Summary")
    s1, s2, s3 = st.columns(3)
    s1.metric("Task Completed", task_name)
    s2.metric("Recording Duration", helpers.format_seconds(analysis["duration_seconds"]))
    s3.metric("Landmark Detection Quality", result["detection_quality_label"])
    if p_id:
        st.caption(f"Participant / Session ID: **{p_id}**" + (f" — {s_note}" if s_note else ""))

    st.write("")
    st.subheader("Objective Video-Derived Measurements")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Taps Detected", analysis["num_taps"])
    m2.metric("Average Frequency", helpers.format_hz(analysis["avg_frequency"]))
    m3.metric("Movement Consistency", fx.label_consistency(analysis["timing_variability"]))
    m4.metric("Amplitude Variability", fx.label_variability(analysis["amplitude_variability"]))

    m5, m6, m7, m8 = st.columns(4)
    m5.metric("Avg. Amplitude (normalized)",
              f"{analysis['avg_amplitude']:.3f}" if analysis["avg_amplitude"] is not None else "N/A")
    m6.metric("Min / Max Amplitude",
              f"{analysis['min_amplitude']:.3f} / {analysis['max_amplitude']:.3f}"
              if analysis["min_amplitude"] is not None else "N/A")
    m7.metric("Timing Variability (CV%)", f"{analysis['timing_variability']:.1f}%")
    m8.metric("Performance Trend (Speed)", analysis["frequency_trend"])

    st.caption(
        "All values are measured directly from detected hand landmarks. 'Normalized' "
        "amplitude is relative to your hand's own size, so it's comparable across "
        "recordings taken at different distances from the camera."
    )

    st.divider()
    st.subheader("Interactive Visualizations")
    st.plotly_chart(visualization.build_distance_signal_figure(analysis), use_container_width=True)

    g1, g2 = st.columns(2)
    with g1:
        fig_cycle = visualization.build_cycle_timing_figure(analysis)
        if fig_cycle:
            st.plotly_chart(fig_cycle, use_container_width=True)
        else:
            st.info("Not enough complete cycles detected to show cycle timing.")
    with g2:
        fig_freq = visualization.build_frequency_trend_figure(analysis)
        if fig_freq:
            st.plotly_chart(fig_freq, use_container_width=True)
        else:
            st.info("Not enough complete cycles detected to show a frequency trend.")

    st.plotly_chart(visualization.build_summary_bar_figure(analysis), use_container_width=True)

    if result.get("annotated_video_path"):
        with st.expander("▶ View annotated video (hand landmarks overlay)"):
            try:
                with open(result["annotated_video_path"], "rb") as f:
                    st.video(f.read())
            except Exception:
                st.caption("Annotated video preview is not available for this recording.")

    st.divider()
    st.subheader("Experimental AI-Assisted Interpretation")
    st.caption(
        "Generated automatically from the measurements above using simple, "
        "transparent rules — not a trained diagnostic model."
    )
    for s in interpretation.interpret_finger_tapping(analysis):
        st.write(f"• {s}")

    st.warning(
        "This is not a medical diagnosis. If you have concerns about your movement "
        "or motor symptoms, please consult a qualified healthcare professional.",
        icon="⚕️",
    )

    st.divider()
    st.subheader("📥 Export Data for Research Use")
    summary_row = report_generator.build_summary_row(analysis, p_id, s_note)

    exp1, exp2, exp3 = st.columns(3)
    with exp1:
        st.download_button(
            "⬇ Download JSON Report",
            data=report_generator.build_json_report(analysis, summary_row),
            file_name=f"parkinvision_report_{p_id or 'session'}.json",
            mime="application/json",
            use_container_width=True,
        )
    with exp2:
        st.download_button(
            "⬇ Download Raw Signal (CSV)",
            data=report_generator.build_signal_csv(analysis),
            file_name=f"parkinvision_signal_{p_id or 'session'}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with exp3:
        if st.button("➕ Add to Session Log", use_container_width=True):
            log_path = report_generator.append_to_session_log(summary_row)
            st.success(f"Added to session log: {log_path}")

    with st.expander("📊 View / download the full session log (all recordings so far)"):
        log_contents = report_generator.read_session_log()
        if log_contents:
            st.code(log_contents, language="csv")
            st.download_button(
                "⬇ Download Full Session Log (CSV)",
                data=log_contents,
                file_name="parkinvision_session_log.csv",
                mime="text/csv",
            )
        else:
            st.caption("No entries yet — click 'Add to Session Log' above.")
