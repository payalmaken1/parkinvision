"""
visualization.py
-----------------
Builds the interactive Plotly figures used on the Results Dashboard.
Kept separate from analysis logic so new tasks can reuse these builders.
"""

import numpy as np
import plotly.graph_objects as go

from utils import config


def build_distance_signal_figure(result: dict) -> go.Figure:
    """
    Thumb-index distance vs. time, with detected tapping peaks (fingers
    apart) and troughs (fingers together) marked.
    """
    timestamps = result["timestamps"]
    raw = result["raw_distances"]
    smoothed = result["smoothed_distances"]
    peak_idx = result["peak_indices"]
    trough_idx = result["trough_indices"]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=timestamps, y=raw, mode="lines", name="Raw signal",
        line=dict(color="lightgray", width=1),
        hovertemplate="t=%{x:.2f}s<br>distance=%{y:.3f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=timestamps, y=smoothed, mode="lines", name="Smoothed signal",
        line=dict(color=config.COLOR_PRIMARY, width=2.5),
        hovertemplate="t=%{x:.2f}s<br>distance=%{y:.3f}<extra></extra>",
    ))

    if len(peak_idx) > 0:
        fig.add_trace(go.Scatter(
            x=timestamps[peak_idx], y=smoothed[peak_idx], mode="markers",
            name="Detected tap (open)", marker=dict(color=config.COLOR_WARNING, size=9, symbol="circle"),
        ))
    if len(trough_idx) > 0:
        fig.add_trace(go.Scatter(
            x=timestamps[trough_idx], y=smoothed[trough_idx], mode="markers",
            name="Fingers together", marker=dict(color=config.COLOR_ACCENT, size=8, symbol="x"),
        ))

    fig.update_layout(
        title="Thumb-Index Distance Over Time",
        xaxis_title="Time (seconds)",
        yaxis_title="Normalized distance (hand-size units)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        template="plotly_white",
        height=420,
        margin=dict(t=70),
    )
    return fig


def build_cycle_timing_figure(result: dict) -> go.Figure:
    """Bar chart of the duration of each detected tapping cycle."""
    durations = result["cycle_durations"]
    if not durations:
        return None

    cycle_numbers = list(range(1, len(durations) + 1))
    mean_duration = float(np.mean(durations))

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=cycle_numbers, y=durations, name="Cycle duration",
        marker_color=config.COLOR_PRIMARY,
        hovertemplate="Cycle %{x}<br>%{y:.3f} s<extra></extra>",
    ))
    fig.add_hline(y=mean_duration, line_dash="dash", line_color=config.COLOR_WARNING,
                  annotation_text=f"Mean = {mean_duration:.3f}s", annotation_position="top right")

    fig.update_layout(
        title="Time Between Consecutive Taps (Cycle Duration)",
        xaxis_title="Cycle number",
        yaxis_title="Duration (seconds)",
        template="plotly_white",
        height=380,
        margin=dict(t=70),
    )
    return fig


def build_frequency_trend_figure(result: dict) -> go.Figure:
    """
    Instantaneous tapping frequency (1 / cycle duration) plotted against
    time, to visualize whether tapping speed changes over the recording.
    """
    durations = result["cycle_durations"]
    times = result["cycle_times"]
    if not durations:
        return None

    frequencies = [1.0 / d if d > 0 else 0.0 for d in durations]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=times, y=frequencies, mode="lines+markers", name="Tapping frequency",
        line=dict(color=config.COLOR_ACCENT, width=2.5), marker=dict(size=7),
        hovertemplate="t=%{x:.2f}s<br>%{y:.2f} Hz<extra></extra>",
    ))

    duration_total = result["duration_seconds"]
    fig.add_vline(x=duration_total / 2, line_dash="dot", line_color="gray",
                  annotation_text="Midpoint", annotation_position="top")

    fig.update_layout(
        title="Tapping Frequency Over Time",
        xaxis_title="Time (seconds)",
        yaxis_title="Frequency (taps/second)",
        template="plotly_white",
        height=380,
        margin=dict(t=70),
    )
    return fig


def build_summary_bar_figure(result: dict) -> go.Figure:
    """Simple bar chart comparing key normalized-scale summary metrics."""
    labels = []
    values = []

    if result.get("avg_frequency") is not None:
        labels.append("Avg. Frequency (Hz)")
        values.append(round(result["avg_frequency"], 2))
    if result.get("avg_amplitude") is not None:
        labels.append("Avg. Amplitude (norm.)")
        values.append(round(result["avg_amplitude"], 2))
    labels.append("Timing Variability (%)")
    values.append(round(result["timing_variability"], 1))
    labels.append("Amplitude Variability (%)")
    values.append(round(result["amplitude_variability"], 1))

    fig = go.Figure(go.Bar(
        x=labels, y=values, marker_color=config.COLOR_PRIMARY,
        text=values, textposition="auto",
    ))
    fig.update_layout(
        title="Feature Summary",
        template="plotly_white",
        height=380,
        margin=dict(t=70),
        yaxis_title="Value",
    )
    return fig
