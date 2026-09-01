"""
helpers.py
----------
Small, generic utility functions used across ParkinVision:
- temp file management
- basic video quality checks
- formatting helpers for the UI
"""

import os
import tempfile
import uuid
import cv2

from utils import config


def get_temp_dir() -> str:
    """Return (and create if needed) a session-scoped temp directory."""
    temp_root = os.path.join(tempfile.gettempdir(), config.TEMP_DIR_NAME)
    os.makedirs(temp_root, exist_ok=True)
    return temp_root


def save_uploaded_file(uploaded_file) -> str:
    """
    Save a Streamlit UploadedFile object to a temporary path on disk and
    return that path. Video processing libraries (OpenCV/MediaPipe) need a
    real file path or bytes buffer, not the Streamlit file object directly.
    """
    temp_dir = get_temp_dir()
    suffix = os.path.splitext(uploaded_file.name)[1] or ".mp4"
    file_path = os.path.join(temp_dir, f"{uuid.uuid4().hex}{suffix}")
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path


def cleanup_temp_file(file_path: str) -> None:
    """Best-effort deletion of a temporary file. Never raises."""
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
    except OSError:
        pass


def get_video_metadata(video_path: str) -> dict:
    """
    Read basic metadata (fps, frame count, duration, resolution) from a
    video file using OpenCV. Returns a dict; values are None if the file
    could not be opened.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {
            "opened": False,
            "fps": None,
            "frame_count": None,
            "duration_seconds": None,
            "width": None,
            "height": None,
        }

    fps = cap.get(cv2.CAP_PROP_FPS) or 0
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    duration = (frame_count / fps) if fps > 0 else None
    cap.release()

    return {
        "opened": True,
        "fps": fps,
        "frame_count": frame_count,
        "duration_seconds": duration,
        "width": width,
        "height": height,
    }


def validate_video(video_path: str) -> dict:
    """
    Run basic sanity checks on a video file before running the full
    landmark-detection pipeline on it. Returns a dict with:
        - is_valid (bool)
        - messages (list[str])  -- human-readable feedback for the user
        - metadata (dict)
    """
    messages = []
    metadata = get_video_metadata(video_path)

    if not metadata["opened"]:
        return {
            "is_valid": False,
            "messages": ["Could not open the video file. Please try a different file or format."],
            "metadata": metadata,
        }

    is_valid = True

    if metadata["fps"] is None or metadata["fps"] < config.MIN_ACCEPTABLE_FPS:
        messages.append(
            f"Video frame rate is very low ({metadata['fps']:.1f} fps). "
            "Timing-based measurements may be unreliable."
        )

    duration = metadata["duration_seconds"]
    if duration is None:
        messages.append("Could not determine video duration.")
        is_valid = False
    elif duration < config.MIN_VIDEO_DURATION_SECONDS:
        messages.append(
            f"Video is too short ({duration:.1f}s). Please provide a recording of "
            f"approximately {config.TASK_DURATION_SECONDS} seconds."
        )
        is_valid = False
    elif duration > config.MAX_VIDEO_DURATION_SECONDS:
        messages.append(
            f"Video is quite long ({duration:.1f}s). Only the first "
            f"{config.MAX_VIDEO_DURATION_SECONDS:.0f} seconds will be analyzed."
        )

    if metadata["width"] and metadata["height"]:
        if metadata["width"] < 320 or metadata["height"] < 240:
            messages.append(
                "Video resolution is low, which may reduce landmark-detection accuracy."
            )

    if not messages:
        messages.append("Video passed basic quality checks.")

    return {"is_valid": is_valid, "messages": messages, "metadata": metadata}


def format_seconds(value) -> str:
    if value is None:
        return "N/A"
    return f"{value:.1f} s"


def format_hz(value) -> str:
    if value is None:
        return "N/A"
    return f"{value:.2f} Hz"


def quality_label_from_detection_rate(detection_rate: float) -> str:
    """Translate a raw hand-detection rate (0-1) into a plain-language label."""
    if detection_rate >= 0.85:
        return "Good"
    elif detection_rate >= config.MIN_DETECTION_RATE:
        return "Moderate"
    else:
        return "Limited"
