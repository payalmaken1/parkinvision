"""
video_processor.py
--------------------
Top-level orchestrator that ties together validation, hand tracking, and
task-specific analysis for a single uploaded/recorded video. Pages call
into this module rather than talking to hand_tracking / finger_tapping
directly, keeping the UI code thin.
"""

import os
import uuid

from modules import hand_tracking
from modules import finger_tapping
from utils import helpers, config


def run_finger_tapping_pipeline(video_path: str, generate_annotated_video: bool = True) -> dict:
    """
    Full pipeline for the Finger Tapping task:
        validate -> detect hand landmarks -> compute distance signal ->
        detect cycles -> compute features.

    Returns a dict combining validation info, detection quality, and the
    finger-tapping analysis result (see finger_tapping.analyze_finger_tapping).
    """
    validation = helpers.validate_video(video_path)
    if not validation["is_valid"]:
        return {
            "success": False,
            "stage": "validation",
            "validation": validation,
        }

    annotated_path = None
    if generate_annotated_video:
        temp_dir = helpers.get_temp_dir()
        annotated_path = os.path.join(temp_dir, f"annotated_{uuid.uuid4().hex}.mp4")

    try:
        tracking_result = hand_tracking.process_video_for_hands(video_path, annotated_path)
    except Exception as exc:
        return {
            "success": False,
            "stage": "hand_tracking",
            "error": str(exc),
            "validation": validation,
        }

    if tracking_result["detection_rate"] < config.MIN_DETECTION_RATE:
        return {
            "success": False,
            "stage": "detection_quality",
            "validation": validation,
            "detection_rate": tracking_result["detection_rate"],
            "message": (
                "Hand not clearly detected in enough of the video "
                f"(detected in only {tracking_result['detection_rate']*100:.0f}% of frames). "
                "Please record again with your full hand visible, well lit, "
                "and reasonably close to the camera."
            ),
        }

    analysis = finger_tapping.analyze_finger_tapping(tracking_result)
    if not analysis["success"]:
        return {
            "success": False,
            "stage": "analysis",
            "validation": validation,
            "message": analysis["message"],
        }

    detection_quality_label = helpers.quality_label_from_detection_rate(
        tracking_result["detection_rate"]
    )

    return {
        "success": True,
        "validation": validation,
        "detection_quality_label": detection_quality_label,
        "annotated_video_path": tracking_result["annotated_video_path"],
        "analysis": analysis,
    }
