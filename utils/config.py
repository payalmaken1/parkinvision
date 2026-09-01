"""
config.py
---------
Central place for every tunable constant used across ParkinVision.
Keeping parameters here (instead of scattering magic numbers through the
codebase) makes the pipeline easier to understand, audit, and adjust.
"""

# ---------------------------------------------------------------------------
# General application settings
# ---------------------------------------------------------------------------
APP_NAME = "ParkinVision"
APP_SUBTITLE = "Interactive AI-Based Video Analysis for Motor Assessment"

DISCLAIMER_TEXT = (
    "Disclaimer: This tool is designed for research and motor assessment "
    "support only. It does not provide a medical diagnosis and must not "
    "replace consultation with a qualified healthcare professional."
)

PRIVACY_TEXT = (
    "Uploaded or recorded videos are processed only in memory / temporary "
    "storage for the duration of your session in order to compute the "
    "measurements shown to you. Temporary files are deleted after "
    "processing on a best-effort basis. This is a prototype application: "
    "it is not connected to any permanent database, no video is shared "
    "with third parties, and nothing is retained once your browser session "
    "ends."
)

# ---------------------------------------------------------------------------
# Video validation
# ---------------------------------------------------------------------------
TASK_DURATION_SECONDS = 10          # suggested recording length for each task
MIN_VIDEO_DURATION_SECONDS = 4.0    # reject clips shorter than this
MAX_VIDEO_DURATION_SECONDS = 40.0   # reject clips longer than this (keeps processing fast)
MIN_ACCEPTABLE_FPS = 8              # very low fps videos give unreliable timing
MIN_DETECTION_RATE = 0.5            # fraction of frames that must contain a detected hand

ALLOWED_VIDEO_TYPES = ["mp4", "mov", "avi", "mkv", "webm"]

# ---------------------------------------------------------------------------
# MediaPipe Hands settings
# ---------------------------------------------------------------------------
MEDIAPIPE_MAX_NUM_HANDS = 1
MEDIAPIPE_MIN_DETECTION_CONFIDENCE = 0.5
MEDIAPIPE_MIN_TRACKING_CONFIDENCE = 0.5

# Landmark indices (MediaPipe Hands topology)
THUMB_TIP_ID = 4
INDEX_TIP_ID = 8
WRIST_ID = 0
MIDDLE_MCP_ID = 9   # used to normalize distances by hand size

# ---------------------------------------------------------------------------
# Signal processing / finger tapping
# ---------------------------------------------------------------------------
SMOOTHING_WINDOW = 5            # moving-average window (frames) applied to raw distance signal
MIN_PEAK_PROMINENCE_RATIO = 0.15  # peak must stand out by at least this fraction of signal range
MIN_PEAK_DISTANCE_SECONDS = 0.15  # refuse to count two taps closer together than this (>6.6 Hz cap)

# ---------------------------------------------------------------------------
# Output / temp file handling
# ---------------------------------------------------------------------------
TEMP_DIR_NAME = "parkinvision_tmp"
ANNOTATED_VIDEO_FPS_CAP = 30   # cap fps used when writing the annotated preview video

# ---------------------------------------------------------------------------
# Research data export / session log
# ---------------------------------------------------------------------------
# Every completed analysis can optionally be appended as one row to a local
# CSV log, so a researcher running multiple participants/trials ends up with
# a single tidy dataset (one row per recording) suitable for statistical
# analysis in a paper, without needing any external database.
DATA_DIR_NAME = "data"
SESSION_LOG_FILENAME = "session_log.csv"

# ---------------------------------------------------------------------------
# UI colors (kept simple / medical-research feel)
# ---------------------------------------------------------------------------
COLOR_PRIMARY = "#2C6E91"
COLOR_ACCENT = "#4FB0A5"
COLOR_WARNING = "#E0A526"
COLOR_BG_CARD = "#F4F8FA"
