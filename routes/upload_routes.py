"""
upload_routes.py
-----------------
Handles the "Upload Image" page: rendering the form and processing
uploaded vehicle photos through the recognition pipeline.
"""

import os
import uuid
from flask import Blueprint, render_template, request, jsonify, current_app
from werkzeug.utils import secure_filename

from config import Config
from services import recognition_pipeline

upload_bp = Blueprint("upload", __name__)


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS


@upload_bp.route("/upload")
def upload_page():
    return render_template("upload.html", active_page="upload")


@upload_bp.route("/api/upload", methods=["POST"])
def upload_image_api():
    if "image" not in request.files:
        return jsonify({"success": False, "error": "No image file was included in the request."}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"success": False, "error": "No file selected."}), 400

    if not _allowed_file(file.filename):
        return jsonify({
            "success": False,
            "error": f"Unsupported file type. Allowed: {', '.join(sorted(Config.ALLOWED_EXTENSIONS))}",
        }), 400

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    safe_name = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4().hex[:10]}_{safe_name}"
    save_path = os.path.join(Config.UPLOAD_FOLDER, unique_name)
    file.save(save_path)

    try:
        result = recognition_pipeline.process_image_file(save_path, source="upload")
    except Exception as exc:  # pragma: no cover - defensive catch for demo robustness
        current_app.logger.exception("Unhandled error while processing uploaded image")
        return jsonify({"success": False, "error": f"Unexpected server error: {exc}"}), 500

    status_code = 200 if result.get("success") else 200  # still 200 so the UI can show a graceful message
    return jsonify(result), status_code
