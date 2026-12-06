"""
settings_routes.py
---------------------
Simple settings/about page: shows current configuration values and
lets the user wipe all history from one place. No secrets are exposed.
"""

from flask import Blueprint, render_template, jsonify
from config import Config
from services import db_service

settings_bp = Blueprint("settings", __name__)


@settings_bp.route("/settings")
def settings_page():
    info = {
        "ocr_languages": Config.OCR_LANGUAGES,
        "ocr_gpu": Config.OCR_GPU,
        "min_confidence_threshold": Config.MIN_CONFIDENCE_THRESHOLD,
        "camera_index": Config.CAMERA_INDEX,
        "database_path": Config.DATABASE_PATH,
        "haar_cascade": Config.HAAR_CASCADE_NAME,
    }
    stats = db_service.get_dashboard_stats()
    return render_template("settings.html", info=info, stats=stats, active_page="settings")
