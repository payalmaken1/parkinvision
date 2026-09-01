# 🧠 ParkinVision

**Interactive AI-Based Video Analysis for Motor Assessment**

> ⚠️ **Disclaimer:** This tool is designed for research and motor assessment
> support only. It does not provide a medical diagnosis and must not
> replace consultation with a qualified healthcare professional.

---

## What This Version Includes

This version is built for **research use**: reliable video input (upload or
lightweight in-browser recording), results shown inline on a single page,
and proper data export so results feed directly into statistical analysis.

- ✅ Streamlit interface with a single combined Assessment page — no
  navigating between pages to see results
- ✅ **Two ways to provide a video:**
  - **Upload** — the reliable, deterministic path
  - **Record in browser** — a small vanilla-JavaScript widget (browser
    `MediaRecorder` API), not `streamlit-webrtc`/`aiortc`. It loads
    instantly and needs no extra Python packages. It records, then
    downloads the file to your computer; you then select that file in the
    Upload tab. This keeps analysis running on a real file on disk, which
    is what makes the pipeline reliable and reproducible.
- ✅ Hand-landmark detection using MediaPipe's Hand Landmarker (Tasks API)
- ✅ A complete **Finger Tapping** assessment: signal extraction, cycle
  detection, and objective features (count, frequency, amplitude, timing
  and amplitude variability, first-half-vs-second-half trend)
- ✅ Interactive Plotly dashboard, shown immediately below the video input
  on the same page after analysis — plus an optional annotated video
  preview (off by default, since it's the slowest part of analysis)
- ✅ Non-diagnostic, rule-based interpretation (never a diagnosis)
- ✅ **Research data export**:
  - per-recording JSON report (summary + full raw signal + methodology note)
  - per-recording raw-signal CSV (timestamp, distance) for re-analysis
  - an append-only `data/session_log.csv` — one row per analyzed recording,
    so running the app across multiple participants/trials builds a single
    tidy dataset without manual bookkeeping

**Hand Opening/Closing, Hand Rotation, and Gait Assessment are not yet
implemented** — the modular structure supports adding them later.

No trained/validated disease-classification model is included (see
`modules/ml_model.py`). No accuracy, sensitivity, specificity, or AUC
numbers are reported anywhere, because none exist for this tool yet.

---

## Project Structure

```
ParkinVision/
│
├── app.py                       # Home page (entry point)
├── requirements.txt
├── README.md
├── .gitignore
│
├── pages/
│   ├── 1_About_Assessment.py    # how it works, privacy, technology explainer
│   └── 2_Assessment.py          # single page: task, video input, analyze, results, export
│
├── modules/
│   ├── hand_tracking.py         # MediaPipe Hand Landmarker wrapper (Tasks API)
│   ├── finger_tapping.py        # finger-tapping specific analysis
│   ├── feature_extraction.py    # shared signal-processing helpers
│   ├── visualization.py         # Plotly figure builders
│   ├── video_processor.py       # orchestrates validation + tracking + analysis
│   ├── interpretation.py        # non-diagnostic interpretive text
│   ├── report_generator.py      # research data export (CSV/JSON, session log)
│   └── ml_model.py              # placeholder for a future validated ML model
│
├── utils/
│   ├── config.py                 # all tunable constants in one place
│   └── helpers.py                # temp files, video validation, formatting
│
├── models/                      # auto-created; hand_landmarker.task cached here
├── data/                        # auto-created; session_log.csv lives here
└── assets/
```

`models/` and `data/` are created automatically the first time you run the
app and are excluded from git via `.gitignore` — the model file is a large
binary that re-downloads on demand, and session data is local
participant-linked research data that shouldn't be pushed to a public repo.

---

## Running It Locally

### 1. Install Python

Any recent Python 3.9–3.14 works.

### 2. Set up and install

```bash
cd ParkinVision
python -m venv venv

# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Run

```bash
streamlit run app.py
```

Your browser opens at `http://localhost:8501`.

### 4. Use it

1. Click **Start Assessment** → choose **Finger Tapping**.
2. (Optional, for research use) enter a Participant/Session ID and note.
3. Provide a video either by:
   - **Upload a video** tab: pick a ~10 second file of yourself tapping
     thumb and index finger, hand clearly visible and well lit, OR
   - **Record in browser** tab: click Start Camera → Start Recording →
     Stop & Download, then switch to the Upload tab and select the file
     that just downloaded (browser recording saves a file rather than
     handing it straight to the app, which keeps analysis reliable and
     reproducible).
4. Click **Analyze Recording**. The first time you do this, expect a short
   pause while the app downloads a small hand-detection model file — this
   happens once and is cached afterward. Leave "Generate annotated video
   preview" unchecked for the fastest analysis.
5. Results (metrics, graphs, interpretation) appear directly below on the
   same page — no need to navigate anywhere else.
6. Use the **Export Data for Research Use** section to download the JSON
   report, the raw-signal CSV, and/or add the recording to your running
   session-log dataset.

---

## Using It for a Research Study / Paper

This version is built around producing a clean, analyzable dataset:

- Run the app once per participant/trial, filling in the **Participant /
  Session ID** field each time.
- After each analysis, click **➕ Add to Session Log** in the Results
  section. This appends one row (all objective features, no raw video) to
  `data/session_log.csv`.
- Once you've collected multiple sessions, expand **"View / download the
  full session log"** to download the entire dataset as one CSV — ready to
  import into Python/R/SPSS/Excel for statistical analysis.
- The per-recording JSON report includes a `methodology_note` field and the
  full raw/smoothed signal, useful as supplementary material if you need to
  document or justify the exact processing pipeline in your paper.
- The **exact formulas and parameters** used (smoothing window, peak-
  detection thresholds, normalization method) are documented as comments in
  `utils/config.py`, `modules/finger_tapping.py`, and
  `modules/feature_extraction.py` — cite/describe these directly rather than
  treating the tool as a black box.

**Important for methodology sections:** this tool uses transparent,
rule-based signal processing (moving-average smoothing +
`scipy.signal.find_peaks` cycle detection), not a trained/validated
machine-learning model. Report it as such — do not describe its
interpretive statements as AI-diagnosed or clinically validated output.

---

## Deploying to Streamlit Community Cloud

1. Push the `ParkinVision` folder to a **public GitHub repository**
   (`.gitignore` already excludes `venv/`, `models/`, and `data/` — do not
   manually upload those).
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with
   GitHub, click **New app**, select your repository, set the main file
   path to `app.py`, and click **Deploy**.

Note: any data added to the session log on a deployed cloud instance is
**not persistent** across app restarts/redeploys — for a real study,
download the session log CSV regularly, or run the app locally per session.

---

## Why Analysis Takes a Moment (Not a Bug)

Analyzing a ~10 second video means running AI hand-detection on every
single frame (roughly 200–300 frames for a typical recording) — that's
genuine CPU work, not a stall. A few things you can do to keep it fast:

- Leave **"Generate annotated video preview"** unchecked (this is the
  slowest optional step, since it re-encodes an entire second video).
- The very first analysis in a fresh install is slower than the rest,
  because it also downloads a small (~10MB) detection model once.
- Shorter, lower-resolution videos analyze faster than long, high-res ones.

---

## Known Limitations (Honest, By Design)

- Only **Finger Tapping** is fully implemented.
- Distances are normalized by an approximate 2D hand-size estimate, not true
  3D calibration — amplitude values are relative, not absolute physical
  measurements.
- No clinically validated machine-learning classifier is included; the
  "interpretation" section is transparent, rule-based description, not an
  AI diagnosis.
- Detection quality depends on lighting, camera resolution, and how clearly
  the hand is visible.
- The session log is a local CSV file, not a database — back it up
  regularly if running a real study.

---

## Roadmap (Not Yet Built)

- Hand Opening/Closing task (`modules/hand_movement.py`)
- Hand Rotation task (`modules/hand_rotation.py`)
- Optional experimental Gait Assessment using MediaPipe Pose
- Combined multi-task comparison dashboard
- PDF-formatted report generation
- Integration of a properly trained and validated ML model, if/when a
  legitimate labeled dataset becomes available
