"""
camera_service.py
------------------
Manages the OpenCV VideoCapture device for the live webcam feature and
streams frames to the browser as MJPEG (multipart/x-mixed-replace), which
is the standard lightweight way to show a live feed in an <img> tag
without needing WebRTC.

The actual plate recognition on a captured frame is triggered separately
(via the /api/camera/capture endpoint) using recognition_pipeline.process_frame,
so the live preview itself stays fast and does not run OCR on every frame.
"""

import cv2
import threading
import time
from config import Config

_camera = None
_camera_lock = threading.Lock()


def start_camera(index: int = None):
    global _camera
    with _camera_lock:
        if _camera is None or not _camera.isOpened():
            _camera = cv2.VideoCapture(index if index is not None else Config.CAMERA_INDEX)
            time.sleep(0.3)  # allow the camera hardware a moment to initialise
    return _camera is not None and _camera.isOpened()


def stop_camera():
    global _camera
    with _camera_lock:
        if _camera is not None:
            _camera.release()
            _camera = None


def is_camera_active() -> bool:
    return _camera is not None and _camera.isOpened()


def get_current_frame():
    """Return a single BGR frame (numpy array) or None if the camera is unavailable."""
    global _camera
    with _camera_lock:
        if _camera is None or not _camera.isOpened():
            return None
        success, frame = _camera.read()
    return frame if success else None


def generate_mjpeg_stream():
    """Generator yielding multipart JPEG frames for the <img src="/video_feed"> tag."""
    while True:
        frame = get_current_frame()
        if frame is None:
            time.sleep(0.2)
            continue

        ok, buffer = cv2.imencode(".jpg", frame)
        if not ok:
            continue

        frame_bytes = buffer.tobytes()
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )
        time.sleep(0.04)  # ~25 fps cap to keep CPU usage reasonable
