"""
hand_tracking.py
-----------------
Thin, reusable wrapper around MediaPipe's Hand Landmarker (Tasks API).

MediaPipe removed the older `mp.solutions.hands` API in recent releases
(0.10.30+ / 1.0.x), which is the only version with Windows wheels for
current Python versions (3.12+). This module uses the modern
`mediapipe.tasks` API instead, which requires a small model file
(hand_landmarker.task) that is downloaded automatically on first run
and cached locally in the `models/` folder.

This module knows nothing about "finger tapping" or any specific task -
it only detects and records hand landmarks. Task-specific interpretation
lives in modules like finger_tapping.py.
"""

import os
import urllib.request

import cv2
import mediapipe as mp
import numpy as np

from utils import config

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode
HAND_CONNECTIONS = mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS
draw_landmarks = mp.tasks.vision.drawing_utils.draw_landmarks

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
MODEL_PATH = os.path.join(MODEL_DIR, "hand_landmarker.task")
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/latest/hand_landmarker.task"
)


def ensure_model_downloaded() -> str:
    """
    Make sure the hand_landmarker.task model file exists locally, downloading
    it once from Google's official MediaPipe model store if needed. Returns
    the local file path. Raises a clear error if the download fails (e.g. no
    internet access) rather than failing with a cryptic MediaPipe error.
    """
    os.makedirs(MODEL_DIR, exist_ok=True)
    if os.path.exists(MODEL_PATH) and os.path.getsize(MODEL_PATH) > 1_000_000:
        return MODEL_PATH

    try:
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    except Exception as exc:
        raise RuntimeError(
            "Could not download the required hand-detection model file "
            f"(hand_landmarker.task) from {MODEL_URL}. Please check your "
            f"internet connection and try again. Original error: {exc}"
        )

    if not os.path.exists(MODEL_PATH) or os.path.getsize(MODEL_PATH) < 1_000_000:
        raise RuntimeError(
            "The hand-detection model file did not download correctly. "
            "Please delete the 'models' folder and try again."
        )
    return MODEL_PATH


def process_video_for_hands(video_path: str, annotated_output_path: str = None) -> dict:
    """
    Run MediaPipe's Hand Landmarker over every frame of the given video.

    Parameters
    ----------
    video_path : str
        Path to the input video file.
    annotated_output_path : str, optional
        If provided, an annotated copy of the video (with hand landmarks
        drawn) is written to this path.

    Returns
    -------
    dict with keys:
        frames: list of per-frame dicts:
            {
                "frame_index": int,
                "timestamp": float (seconds),
                "hand_detected": bool,
                "landmarks": list of (x, y, z) in normalized image coords, or None,
                "detection_confidence": float or None,
            }
        fps: float
        frame_count: int
        duration_seconds: float
        detection_rate: float (fraction of frames with a detected hand)
        annotated_video_path: str or None
    """
    model_path = ensure_model_downloaded()

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if fps <= 0:
        fps = 30.0
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    writer = None
    if annotated_output_path:
        write_fps = min(fps, config.ANNOTATED_VIDEO_FPS_CAP)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(annotated_output_path, fourcc, write_fps,
                                  (frame_width, frame_height))

    frames_data = []
    detected_count = 0
    frame_index = 0
    last_timestamp_ms = -1

    options = HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=model_path),
        running_mode=VisionRunningMode.VIDEO,
        num_hands=config.MEDIAPIPE_MAX_NUM_HANDS,
        min_hand_detection_confidence=config.MEDIAPIPE_MIN_DETECTION_CONFIDENCE,
        min_hand_presence_confidence=config.MEDIAPIPE_MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=config.MEDIAPIPE_MIN_TRACKING_CONFIDENCE,
    )

    with HandLandmarker.create_from_options(options) as landmarker:
        while True:
            success, frame = cap.read()
            if not success:
                break

            timestamp = frame_index / fps
            timestamp_ms = int(timestamp * 1000)
            # Timestamps passed to detect_for_video must be strictly increasing.
            if timestamp_ms <= last_timestamp_ms:
                timestamp_ms = last_timestamp_ms + 1
            last_timestamp_ms = timestamp_ms

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            hand_detected = bool(result.hand_landmarks)
            landmarks = None
            confidence = None

            if hand_detected:
                detected_count += 1
                hand_landmarks = result.hand_landmarks[0]
                landmarks = [(lm.x, lm.y, lm.z) for lm in hand_landmarks]
                if result.handedness:
                    confidence = result.handedness[0][0].score

                if writer is not None:
                    draw_landmarks(frame, hand_landmarks, HAND_CONNECTIONS)

            if writer is not None:
                writer.write(frame)

            frames_data.append({
                "frame_index": frame_index,
                "timestamp": timestamp,
                "hand_detected": hand_detected,
                "landmarks": landmarks,
                "detection_confidence": confidence,
            })

            frame_index += 1

    cap.release()
    if writer is not None:
        writer.release()

    total_frames = len(frames_data)
    detection_rate = (detected_count / total_frames) if total_frames > 0 else 0.0
    duration_seconds = total_frames / fps if fps > 0 else 0.0

    return {
        "frames": frames_data,
        "fps": fps,
        "frame_count": total_frames,
        "duration_seconds": duration_seconds,
        "detection_rate": detection_rate,
        "annotated_video_path": annotated_output_path if writer is not None else None,
    }


def get_landmark_xy(frame_entry: dict, landmark_id: int):
    """
    Convenience accessor: returns the (x, y) normalized coordinate of a
    given landmark id for a single frame entry, or None if not detected.
    """
    if not frame_entry.get("hand_detected") or frame_entry.get("landmarks") is None:
        return None
    x, y, _z = frame_entry["landmarks"][landmark_id]
    return np.array([x, y])
