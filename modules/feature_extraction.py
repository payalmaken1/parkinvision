"""
feature_extraction.py
----------------------
Generic signal-processing helpers shared across motor tasks (finger
tapping now; hand open/close, hand rotation, and gait in future phases).

Keeping these here means each task-specific module (e.g. finger_tapping.py)
stays focused on *what* to measure, while this module provides *how* to
measure it robustly.
"""

import numpy as np
from scipy.signal import find_peaks


def moving_average(signal: np.ndarray, window: int) -> np.ndarray:
    """Simple centered moving-average smoothing. Handles short signals safely."""
    if window <= 1 or len(signal) < window:
        return signal.copy()
    kernel = np.ones(window) / window
    # 'same' keeps output length equal to input length
    smoothed = np.convolve(signal, kernel, mode="same")
    return smoothed


def detect_cycles(signal: np.ndarray, timestamps: np.ndarray,
                   min_prominence_ratio: float = 0.15,
                   min_distance_seconds: float = 0.15,
                   fps: float = 30.0) -> dict:
    """
    Detect repeated "open/close" style cycles in a 1D signal (e.g. the
    thumb-index distance over time) by finding peaks (points of maximum
    separation) and troughs (points of minimum separation).

    Returns a dict with peak indices, trough indices, and cycle timing
    information derived from consecutive peaks.
    """
    if len(signal) == 0:
        return {"peak_indices": [], "trough_indices": [], "cycle_durations": [],
                "cycle_times": []}

    signal_range = np.ptp(signal) if len(signal) > 1 else 0.0
    prominence = max(signal_range * min_prominence_ratio, 1e-6)
    min_distance_frames = max(int(min_distance_seconds * fps), 1)

    peak_indices, _ = find_peaks(signal, prominence=prominence, distance=min_distance_frames)
    trough_indices, _ = find_peaks(-signal, prominence=prominence, distance=min_distance_frames)

    cycle_durations = []
    cycle_times = []
    for i in range(1, len(peak_indices)):
        t1 = timestamps[peak_indices[i - 1]]
        t2 = timestamps[peak_indices[i]]
        cycle_durations.append(t2 - t1)
        cycle_times.append((t1 + t2) / 2.0)

    return {
        "peak_indices": peak_indices.tolist(),
        "trough_indices": trough_indices.tolist(),
        "cycle_durations": cycle_durations,
        "cycle_times": cycle_times,
    }


def variability(values) -> float:
    """Coefficient of variation (std/mean) as a percentage. Returns 0 if undefined."""
    values = np.asarray(values, dtype=float)
    if len(values) < 2 or np.mean(values) == 0:
        return 0.0
    return float(np.std(values) / np.mean(values) * 100.0)


def split_first_last_half(values, times, total_duration: float):
    """
    Split a list of per-cycle values into "first half" and "second half"
    of the recording, based on the associated cycle timestamps. Used to
    assess whether performance changes (e.g. fatigues) over the recording.
    """
    values = np.asarray(values, dtype=float)
    times = np.asarray(times, dtype=float)
    midpoint = total_duration / 2.0

    first_half = values[times <= midpoint]
    second_half = values[times > midpoint]
    return first_half, second_half


def label_variability(cv_percent: float) -> str:
    """Translate a coefficient-of-variation percentage into a plain label."""
    if cv_percent < 15:
        return "Low"
    elif cv_percent < 30:
        return "Moderate"
    else:
        return "High"


def label_consistency(cv_percent: float) -> str:
    """Consistency is the inverse framing of variability."""
    if cv_percent < 15:
        return "High"
    elif cv_percent < 30:
        return "Moderate"
    else:
        return "Low"


def label_trend(first_half_mean: float, second_half_mean: float, tolerance: float = 0.12) -> str:
    """
    Compare the average of a metric in the first vs. second half of a
    recording and label the trend. `tolerance` is a relative threshold
    (fraction of the first-half mean) below which the change is
    considered noise rather than a real trend.
    """
    if first_half_mean == 0 or np.isnan(first_half_mean) or np.isnan(second_half_mean):
        return "Not enough data"

    relative_change = (second_half_mean - first_half_mean) / abs(first_half_mean)

    if abs(relative_change) <= tolerance:
        return "Stable"
    elif relative_change < 0:
        return "Reduced"
    else:
        return "Increased"
