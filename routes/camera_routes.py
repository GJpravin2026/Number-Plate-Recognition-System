"""
camera_routes.py
-----------------
Handles the "Live Camera" page: starting/stopping the webcam, streaming
the MJPEG preview, and capturing + recognising a single frame on demand.
"""

from flask import Blueprint, render_template, Response, jsonify
from services import camera_service, recognition_pipeline

camera_bp = Blueprint("camera", __name__)


@camera_bp.route("/live-camera")
def live_camera_page():
    return render_template("live_camera.html", active_page="live_camera")


@camera_bp.route("/api/camera/start", methods=["POST"])
def start_camera_api():
    started = camera_service.start_camera()
    if not started:
        return jsonify({
            "success": False,
            "error": "Could not access a webcam. Make sure a camera is connected and not in use by another app.",
        }), 400
    return jsonify({"success": True, "message": "Camera started."})


@camera_bp.route("/api/camera/stop", methods=["POST"])
def stop_camera_api():
    camera_service.stop_camera()
    return jsonify({"success": True, "message": "Camera stopped."})


@camera_bp.route("/api/camera/status")
def camera_status_api():
    return jsonify({"active": camera_service.is_camera_active()})


@camera_bp.route("/video_feed")
def video_feed():
    return Response(
        camera_service.generate_mjpeg_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@camera_bp.route("/api/camera/capture", methods=["POST"])
def capture_frame_api():
    frame = camera_service.get_current_frame()
    if frame is None:
        return jsonify({
            "success": False,
            "error": "No live camera frame available. Start the camera first.",
        }), 400

    result = recognition_pipeline.process_frame(frame, source="webcam")
    return jsonify(result)
