"""
report_generator.py
---------------------
Turns a finished analysis into research-usable artifacts:

1. A per-recording summary row (dict) of every objective feature.
2. A downloadable JSON report (summary + full raw signal + metadata).
3. A downloadable CSV of the raw time-series signal (timestamp, distance),
   suitable for re-analysis in R/SPSS/Python.
4. An append-only "session log" CSV on disk: one row per analyzed
   recording, so running the app across many participants/trials builds a
   single tidy dataset for statistical analysis in a paper.

Nothing here invents data. Every field is copied directly from the
analysis dict produced by modules/finger_tapping.py.
"""

import csv
import json
import os
from datetime import datetime, timezone

from utils import config, helpers


def build_summary_row(analysis: dict, participant_id: str = "", session_note: str = "") -> dict:
    """
    Flatten a finger-tapping analysis dict into a single tidy row of
    scalar values — one row per recording. This is the row that gets
    written to the session log CSV and is the natural unit of observation
    for statistical analysis (e.g. one row per trial in R/pandas).
    """
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "participant_id": participant_id,
        "session_note": session_note,
        "task": "finger_tapping",
        "duration_seconds": round(analysis["duration_seconds"], 3),
        "fps": round(analysis["fps"], 2),
        "detection_rate": round(analysis["detection_rate"], 4),
        "num_taps": analysis["num_taps"],
        "num_complete_cycles": analysis["num_complete_cycles"],
        "avg_cycle_duration_s": _round_or_blank(analysis["avg_cycle_duration"]),
        "avg_frequency_hz": _round_or_blank(analysis["avg_frequency"]),
        "timing_variability_pct": round(analysis["timing_variability"], 2),
        "avg_amplitude_norm": _round_or_blank(analysis["avg_amplitude"]),
        "min_amplitude_norm": _round_or_blank(analysis["min_amplitude"]),
        "max_amplitude_norm": _round_or_blank(analysis["max_amplitude"]),
        "amplitude_variability_pct": round(analysis["amplitude_variability"], 2),
        "frequency_trend": analysis["frequency_trend"],
        "amplitude_trend": analysis["amplitude_trend"],
    }


def _round_or_blank(value, digits=4):
    return round(value, digits) if value is not None else ""


def build_json_report(analysis: dict, summary_row: dict) -> str:
    """
    Build a full JSON report string: summary fields + the raw and smoothed
    signal arrays + detected cycle timing. Intended as a complete,
    self-contained, machine-readable record of one assessment — useful as
    supplementary material for a paper or for later re-analysis.
    """
    report = {
        "application": config.APP_NAME,
        "disclaimer": config.DISCLAIMER_TEXT,
        "summary": summary_row,
        "signal": {
            "timestamps_seconds": [round(float(t), 4) for t in analysis["timestamps"]],
            "raw_distance": [round(float(d), 6) for d in analysis["raw_distances"]],
            "smoothed_distance": [round(float(d), 6) for d in analysis["smoothed_distances"]],
        },
        "detected_cycles": {
            "peak_indices": analysis["peak_indices"],
            "trough_indices": analysis["trough_indices"],
            "cycle_durations_seconds": [round(float(d), 4) for d in analysis["cycle_durations"]],
            "cycle_times_seconds": [round(float(t), 4) for t in analysis["cycle_times"]],
        },
        "methodology_note": (
            "Thumb-index distance computed per-frame from MediaPipe Hand "
            "Landmarker output, normalized by wrist-to-middle-knuckle distance, "
            "smoothed with a moving average, and cycle-detected with "
            "scipy.signal.find_peaks. See modules/finger_tapping.py and "
            "modules/feature_extraction.py in the application source for exact "
            "parameters and formulas."
        ),
    }
    return json.dumps(report, indent=2)


def build_signal_csv(analysis: dict) -> str:
    """Return a CSV string of the raw time-series signal (one row per frame)."""
    import io
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["timestamp_seconds", "raw_distance_norm", "smoothed_distance_norm"])
    for t, raw, smooth in zip(analysis["timestamps"], analysis["raw_distances"], analysis["smoothed_distances"]):
        writer.writerow([round(float(t), 4), round(float(raw), 6), round(float(smooth), 6)])
    return buffer.getvalue()


def append_to_session_log(summary_row: dict) -> str:
    """
    Append one row to the persistent session_log.csv (creating it with a
    header if it doesn't exist yet). Returns the full path to the log file.

    This lets a researcher run the app across many participants/trials and
    end up with a single tidy CSV dataset without any manual bookkeeping.
    """
    data_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), config.DATA_DIR_NAME
    )
    os.makedirs(data_dir, exist_ok=True)
    log_path = os.path.join(data_dir, config.SESSION_LOG_FILENAME)

    file_exists = os.path.exists(log_path)
    with open(log_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_row.keys()))
        if not file_exists:
            writer.writeheader()
        writer.writerow(summary_row)

    return log_path


def read_session_log() -> str:
    """Return the full contents of the session log CSV as a string, or '' if none exists yet."""
    data_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), config.DATA_DIR_NAME
    )
    log_path = os.path.join(data_dir, config.SESSION_LOG_FILENAME)
    if not os.path.exists(log_path):
        return ""
    with open(log_path, "r", encoding="utf-8") as f:
        return f.read()
