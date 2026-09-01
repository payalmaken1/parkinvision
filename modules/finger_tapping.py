"""
finger_tapping.py
-------------------
Task-specific module for the Finger Tapping assessment.

Pipeline:
1. From per-frame hand landmarks, compute the Euclidean distance between
   the thumb tip (landmark 4) and index fingertip (landmark 8) for every
   frame where a hand was detected.
2. Smooth the resulting signal.
3. Detect tapping cycles (peaks = fingers apart, troughs = fingers together).
4. Compute objective features: count, frequency, amplitude, variability,
   and first-half vs. second-half performance change.

All measurements are computed directly from detected landmarks. Nothing
here is fabricated or estimated without a corresponding calculation.
"""

import numpy as np

from modules import feature_extraction as fx
from utils import config


def _euclidean(p1: np.ndarray, p2: np.ndarray) -> float:
    return float(np.linalg.norm(p1 - p2))


def extract_distance_signal(frames: list) -> dict:
    """
    Build the thumb-index distance time series from hand-tracking output.

    Returns dict with parallel numpy arrays:
        timestamps, distances, detected_mask (bool per original frame)
    Frames where the hand was not detected are excluded from the returned
    series (the signal is only defined where we have landmarks), but the
    detected_mask (aligned to the original frame list) is also returned so
    detection quality can be reported.
    """
    timestamps = []
    distances = []
    detected_mask = []

    for frame in frames:
        detected_mask.append(frame["hand_detected"])
        if not frame["hand_detected"] or frame["landmarks"] is None:
            continue
        landmarks = frame["landmarks"]
        thumb_tip = np.array(landmarks[config.THUMB_TIP_ID][:2])
        index_tip = np.array(landmarks[config.INDEX_TIP_ID][:2])

        # Normalize by an approximate "hand size" (wrist to middle-finger MCP)
        # so that distance-to-camera does not confound amplitude measurements.
        wrist = np.array(landmarks[config.WRIST_ID][:2])
        middle_mcp = np.array(landmarks[config.MIDDLE_MCP_ID][:2])
        hand_scale = _euclidean(wrist, middle_mcp)
        hand_scale = hand_scale if hand_scale > 1e-6 else 1.0

        raw_distance = _euclidean(thumb_tip, index_tip)
        normalized_distance = raw_distance / hand_scale

        timestamps.append(frame["timestamp"])
        distances.append(normalized_distance)

    return {
        "timestamps": np.array(timestamps),
        "distances": np.array(distances),
        "detected_mask": np.array(detected_mask),
    }


def analyze_finger_tapping(hand_tracking_result: dict) -> dict:
    """
    Full finger-tapping analysis given the output of
    hand_tracking.process_video_for_hands().

    Returns a dict of objective, video-derived features plus the raw
    signal (for plotting) and cycle information.
    """
    frames = hand_tracking_result["frames"]
    fps = hand_tracking_result["fps"]
    duration = hand_tracking_result["duration_seconds"]

    signal_data = extract_distance_signal(frames)
    timestamps = signal_data["timestamps"]
    raw_distances = signal_data["distances"]

    if len(raw_distances) < 5:
        return {
            "success": False,
            "message": (
                "Not enough frames with a clearly detected hand to analyze "
                "finger tapping. Please re-record with your hand fully "
                "visible and well lit."
            ),
        }

    smoothed_distances = fx.moving_average(raw_distances, config.SMOOTHING_WINDOW)

    cycles = fx.detect_cycles(
        smoothed_distances,
        timestamps,
        min_prominence_ratio=config.MIN_PEAK_PROMINENCE_RATIO,
        min_distance_seconds=config.MIN_PEAK_DISTANCE_SECONDS,
        fps=fps,
    )

    peak_indices = cycles["peak_indices"]
    trough_indices = cycles["trough_indices"]
    cycle_durations = cycles["cycle_durations"]
    cycle_times = cycles["cycle_times"]

    num_taps = len(peak_indices)
    num_complete_cycles = len(cycle_durations)

    if num_complete_cycles >= 1:
        avg_cycle_duration = float(np.mean(cycle_durations))
        avg_frequency = 1.0 / avg_cycle_duration if avg_cycle_duration > 0 else 0.0
        timing_variability = fx.variability(cycle_durations)
    else:
        avg_cycle_duration = None
        avg_frequency = None
        timing_variability = 0.0

    # Amplitude: for each detected peak, amplitude = distance at that peak
    # minus the distance at the nearest preceding trough (approximate
    # "how far the fingers opened" during that tap).
    amplitudes = []
    for p_idx in peak_indices:
        preceding_troughs = [t for t in trough_indices if t < p_idx]
        if preceding_troughs:
            t_idx = preceding_troughs[-1]
            amplitudes.append(smoothed_distances[p_idx] - smoothed_distances[t_idx])

    if amplitudes:
        avg_amplitude = float(np.mean(amplitudes))
        min_amplitude = float(np.min(amplitudes))
        max_amplitude = float(np.max(amplitudes))
        amplitude_variability = fx.variability(amplitudes)
    else:
        avg_amplitude = min_amplitude = max_amplitude = None
        amplitude_variability = 0.0

    # Performance change over time: compare average frequency (from cycle
    # durations) and amplitude in first half vs. second half of recording.
    if num_complete_cycles >= 2:
        first_durations, second_durations = fx.split_first_last_half(
            cycle_durations, cycle_times, duration
        )
        first_freq = 1.0 / np.mean(first_durations) if len(first_durations) > 0 and np.mean(first_durations) > 0 else None
        second_freq = 1.0 / np.mean(second_durations) if len(second_durations) > 0 and np.mean(second_durations) > 0 else None
        frequency_trend = (
            fx.label_trend(first_freq, second_freq) if first_freq and second_freq else "Not enough data"
        )
    else:
        frequency_trend = "Not enough data"

    if len(amplitudes) >= 2:
        amp_times = [cycle_times[i] for i in range(len(amplitudes)) if i < len(cycle_times)]
        # Guard against length mismatch between amplitudes and cycle_times
        n = min(len(amplitudes), len(cycle_times))
        first_amp, second_amp = fx.split_first_last_half(
            amplitudes[:n], cycle_times[:n], duration
        )
        amplitude_trend = (
            fx.label_trend(np.mean(first_amp), np.mean(second_amp))
            if len(first_amp) > 0 and len(second_amp) > 0 else "Not enough data"
        )
    else:
        amplitude_trend = "Not enough data"

    detection_rate = hand_tracking_result["detection_rate"]

    return {
        "success": True,
        "timestamps": timestamps,
        "raw_distances": raw_distances,
        "smoothed_distances": smoothed_distances,
        "peak_indices": peak_indices,
        "trough_indices": trough_indices,
        "cycle_durations": cycle_durations,
        "cycle_times": cycle_times,
        "num_taps": num_taps,
        "num_complete_cycles": num_complete_cycles,
        "avg_cycle_duration": avg_cycle_duration,
        "avg_frequency": avg_frequency,
        "timing_variability": timing_variability,
        "avg_amplitude": avg_amplitude,
        "min_amplitude": min_amplitude,
        "max_amplitude": max_amplitude,
        "amplitude_variability": amplitude_variability,
        "frequency_trend": frequency_trend,
        "amplitude_trend": amplitude_trend,
        "detection_rate": detection_rate,
        "duration_seconds": duration,
        "fps": fps,
    }
