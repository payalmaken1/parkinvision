"""
interpretation.py
-------------------
Generates carefully worded, non-diagnostic, experimental interpretive
statements from objective motor features. This module NEVER outputs a
disease label, probability, or diagnostic claim. It only describes what
was measured, using conservative language.

There is no trained/validated classification model in this version of
the application. See ml_model.py for the placeholder interface intended
for a future, properly validated model.
"""

from modules import feature_extraction as fx


def interpret_finger_tapping(analysis: dict) -> list:
    """
    Given a finger-tapping analysis dict, return a list of plain-language,
    non-diagnostic interpretive statements describing the measured
    movement pattern.
    """
    statements = []

    if analysis["num_complete_cycles"] < 3:
        statements.append(
            "Too few complete tapping cycles were detected to comment on "
            "consistency or trends. Consider recording a longer or clearer sample."
        )
        return statements

    timing_cv = analysis["timing_variability"]
    amplitude_cv = analysis["amplitude_variability"]
    freq_trend = analysis["frequency_trend"]
    amp_trend = analysis["amplitude_trend"]

    # Timing variability
    timing_label = fx.label_variability(timing_cv)
    if timing_label == "Low":
        statements.append(
            "The analyzed recording showed relatively consistent timing between taps."
        )
    elif timing_label == "Moderate":
        statements.append(
            "The analyzed recording showed some variability in the timing between taps."
        )
    else:
        statements.append(
            "The analyzed recording showed increased variability in movement timing."
        )

    # Amplitude variability
    amplitude_label = fx.label_variability(amplitude_cv)
    if amplitude_label == "Low":
        statements.append(
            "The distance between thumb and index finger during taps was relatively "
            "consistent across the recording."
        )
    elif amplitude_label == "Moderate":
        statements.append(
            "Some variability was observed in how far the thumb and index finger "
            "separated between taps."
        )
    else:
        statements.append(
            "Noticeable variability was observed in the amplitude of finger movement "
            "between taps."
        )

    # Trend over time
    if freq_trend == "Reduced":
        statements.append(
            "A reduction in tapping speed was observed during later portions of "
            "this recording compared to the beginning."
        )
    elif freq_trend == "Increased":
        statements.append(
            "Tapping speed increased during later portions of this recording "
            "compared to the beginning."
        )
    elif freq_trend == "Stable":
        statements.append("Tapping speed remained relatively stable throughout the recording.")

    if amp_trend == "Reduced":
        statements.append(
            "A reduction in movement amplitude was observed during later portions "
            "of this recording."
        )
    elif amp_trend == "Increased":
        statements.append(
            "An increase in movement amplitude was observed during later portions "
            "of this recording."
        )

    # General closing note, added when any irregularity was flagged
    flagged = timing_label == "High" or amplitude_label == "High" or freq_trend == "Reduced" or amp_trend == "Reduced"
    if flagged:
        statements.append(
            "The system detected movement characteristics that may warrant further "
            "evaluation by a qualified healthcare professional."
        )
    else:
        statements.append("No significant abnormal movement pattern was detected in this recording.")

    return statements
