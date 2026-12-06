"""
config.py
----------
Central configuration for the Number Plate Character Recognition System.
Keeping configuration in one place makes the project easier to deploy
on a different machine (paths, DB location, upload limits, etc.)
"""

import os

# Base directory of the project (folder containing this file)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Flask
    SECRET_KEY = os.environ.get("NPR_SECRET_KEY", "dev-secret-key-change-in-production")
    DEBUG = True

    # Folders
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    PROCESSED_FOLDER = os.path.join(BASE_DIR, "static", "processed")
    EXPORT_FOLDER = os.path.join(BASE_DIR, "static", "exports")

    # Allowed image extensions for upload
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "bmp"}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload

    # Database
    DATABASE_PATH = os.path.join(BASE_DIR, "data", "plates.db")

    # OCR / Detection settings
    OCR_LANGUAGES = ["en"]          # EasyOCR language list
    OCR_GPU = False                 # Set True only if a CUDA GPU + torch-cuda is installed
    MIN_CONFIDENCE_THRESHOLD = 0.30  # Below this, a detection is flagged low-confidence

    # Haar cascade file shipped with opencv-python, used for candidate
    # plate-region detection before OCR is run on the cropped region.
    HAAR_CASCADE_NAME = "haarcascade_russian_plate_number.xml"

    # Live camera
    CAMERA_INDEX = 0  # default webcam device index


def ensure_directories():
    """Create all runtime folders if they do not already exist."""
    for folder in [
        Config.UPLOAD_FOLDER,
        Config.PROCESSED_FOLDER,
        Config.EXPORT_FOLDER,
        os.path.dirname(Config.DATABASE_PATH),
    ]:
        os.makedirs(folder, exist_ok=True)
