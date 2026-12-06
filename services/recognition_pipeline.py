"""
recognition_pipeline.py
------------------------
Orchestrates the full end-to-end recognition workflow by calling, in order:

    1. image_processor  (OpenCV)  -> locate + crop the plate region
    2. image_processor  (OpenCV)  -> preprocess the crop for OCR
    3. ocr_service       (AI)     -> read characters from the processed crop
    4. validator      (rule-based)-> check the text against Indian plate rules
    5. db_service                 -> persist the result

This is the single place that ties the "OpenCV vs OCR/AI" pieces
together, so it is easy to point to in a viva/demo: steps 1-2 are
classical computer vision, step 3 is the AI/deep-learning component,
step 4 is plain rule-based validation (not AI).
"""

import os
import cv2
import uuid
from datetime import datetime

from config import Config
from services import image_processor, ocr_service, validator, db_service


def process_image_file(image_path: str, source: str = "upload") -> dict:
    """
    Run the full pipeline on an image already saved to disk.

    Returns a result dictionary describing every stage, suitable for
    both rendering in the UI and for the JSON API response.
    """
    original = cv2.imread(image_path)
    if original is None:
        return {
            "success": False,
            "error": "Could not read the uploaded image. Please upload a valid JPG/PNG file.",
        }

    return _run_pipeline(original, source=source, original_image_path=image_path)


def process_frame(frame, source: str = "webcam") -> dict:
    """
    Run the full pipeline on an in-memory frame captured from a webcam.
    Saves a snapshot of the original frame to disk first (for history/audit).
    """
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    filename = f"webcam_{uuid.uuid4().hex[:10]}.jpg"
    original_path = os.path.join(Config.UPLOAD_FOLDER, filename)
    cv2.imwrite(original_path, frame)

    return _run_pipeline(frame, source=source, original_image_path=original_path)


def _run_pipeline(original, source: str, original_image_path: str) -> dict:
    timestamp = datetime.now().isoformat(timespec="seconds")
    unique_id = uuid.uuid4().hex[:10]

    result = {
        "success": False,
        "source": source,
        "original_image_path": _to_static_url(original_image_path),
        "cropped_image_path": None,
        "processed_image_path": None,
        "annotated_image_path": None,
        "plate_number": "",
        "display_plate": "",
        "confidence": 0.0,
        "is_valid_indian_plate": False,
        "state_code": "",
        "state_name": "",
        "detection_method": None,
        "error": None,
    }

    # ---- Stage 1: OpenCV plate region detection ----
    x, y, w, h, method = image_processor.detect_plate_region(original, Config.HAAR_CASCADE_NAME)

    if x is None:
        result["error"] = "No number plate region could be located in this image."
        _save_record(result, timestamp, status="Failed")
        return result

    result["detection_method"] = method
    cropped = image_processor.crop_region(original, x, y, w, h)

    # Save cropped + annotated original for display in the UI
    cropped_filename = f"cropped_{unique_id}.jpg"
    cropped_path = os.path.join(Config.PROCESSED_FOLDER, cropped_filename)
    cv2.imwrite(cropped_path, cropped)
    result["cropped_image_path"] = _to_static_url(cropped_path)

    annotated = image_processor.draw_detection_box(original, x, y, w, h, label="Plate")
    annotated_filename = f"annotated_{unique_id}.jpg"
    annotated_path = os.path.join(Config.PROCESSED_FOLDER, annotated_filename)
    cv2.imwrite(annotated_path, annotated)
    result["annotated_image_path"] = _to_static_url(annotated_path)

    # ---- Stage 2: OpenCV preprocessing for OCR ----
    try:
        processed = image_processor.preprocess_for_ocr(cropped)
    except ValueError as exc:
        result["error"] = str(exc)
        _save_record(result, timestamp, status="Failed")
        return result

    processed_filename = f"processed_{unique_id}.jpg"
    processed_path = os.path.join(Config.PROCESSED_FOLDER, processed_filename)
    cv2.imwrite(processed_path, processed)
    result["processed_image_path"] = _to_static_url(processed_path)

    # ---- Stage 3: AI OCR (EasyOCR) ----
    ocr_result = ocr_service.run_ocr(processed, languages=Config.OCR_LANGUAGES, gpu=Config.OCR_GPU)

    if not ocr_result["success"]:
        result["error"] = ocr_result["error"] or "OCR could not read any characters from the plate."
        _save_record(result, timestamp, status="Failed", raw_ocr_text=ocr_result.get("raw_text", ""))
        return result

    raw_text = ocr_result["raw_text"]
    confidence = ocr_result["confidence"]

    # ---- Stage 4: Rule-based Indian plate validation ----
    validation = validator.validate_indian_plate(raw_text)

    result.update({
        "success": True,
        "plate_number": validation["clean_text"],
        "display_plate": validation["display_text"],
        "confidence": confidence,
        "is_valid_indian_plate": validation["is_valid"],
        "state_code": validation["state_code"],
        "state_name": validation["state_name"],
    })

    status = "Success" if validation["clean_text"] else "Failed"
    _save_record(result, timestamp, status=status, raw_ocr_text=raw_text)

    return result


def _save_record(result: dict, timestamp: str, status: str, raw_ocr_text: str = ""):
    db_service.insert_detection({
        "plate_number": result.get("plate_number", ""),
        "raw_ocr_text": raw_ocr_text,
        "confidence": result.get("confidence", 0.0),
        "is_valid_indian_plate": result.get("is_valid_indian_plate", False),
        "state_code": result.get("state_code", ""),
        "source": result.get("source", "upload"),
        "status": status,
        "original_image_path": result.get("original_image_path", ""),
        "cropped_image_path": result.get("cropped_image_path", ""),
        "processed_image_path": result.get("processed_image_path", ""),
        "detection_method": result.get("detection_method", "") or "",
        "created_at": timestamp,
    })


def _to_static_url(abs_path: str) -> str:
    """Convert an absolute filesystem path under /static into a Flask static URL path."""
    if not abs_path:
        return ""
    normalized = abs_path.replace("\\", "/")
    idx = normalized.find("/static/")
    if idx == -1:
        return normalized
    return "/" + normalized[idx + 1:]
