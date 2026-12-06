"""
ocr_service.py
---------------
This is the ONLY module in the project that performs AI-based text
recognition. It wraps EasyOCR (a deep-learning OCR engine built on
PyTorch) so that character recognition is clearly separated from the
classical OpenCV image processing done in `image_processor.py`.

Why EasyOCR:
    - Pure Python, pip-installable, no external binary (unlike Tesseract
      which needs a separate system install on Windows).
    - Ships pretrained deep-learning detection + recognition models,
      which is the "AI" component referenced in the project title.

The EasyOCR Reader object is expensive to create (it loads neural
network weights into memory), so it is created ONCE and reused for
every request (singleton pattern) rather than per-image.
"""

import re
import threading

_reader = None
_reader_lock = threading.Lock()
_init_error = None


def get_reader(languages=None, gpu=False):
    """
    Lazily initialise and return a singleton EasyOCR Reader.
    Thread-safe: Flask's dev server can handle concurrent requests.
    """
    global _reader, _init_error

    if _reader is not None:
        return _reader

    with _reader_lock:
        if _reader is None and _init_error is None:
            try:
                import easyocr  # imported here so the whole app doesn't crash if not yet installed
                _reader = easyocr.Reader(languages or ["en"], gpu=gpu)
            except Exception as exc:  # pragma: no cover - environment dependent
                _init_error = str(exc)
                raise

    return _reader


def run_ocr(image, languages=None, gpu=False):
    """
    Run EasyOCR on a numpy BGR/gray image (as produced by OpenCV).

    Returns a dict:
        {
            "raw_text": "TN01AB1234",     # all detected text segments joined
            "confidence": 0.934,          # average confidence across segments (0-1)
            "segments": [ {"text": "...", "confidence": 0.93, "box": [...]} , ...],
            "success": True/False,
            "error": None or str
        }
    """
    result = {
        "raw_text": "",
        "confidence": 0.0,
        "segments": [],
        "success": False,
        "error": None,
    }

    try:
        reader = get_reader(languages, gpu)
    except Exception as exc:
        result["error"] = f"EasyOCR failed to initialise: {exc}"
        return result

    try:
        detections = reader.readtext(image)
    except Exception as exc:
        result["error"] = f"EasyOCR failed while reading the image: {exc}"
        return result

    if not detections:
        result["error"] = "No text detected in the plate region."
        return result

    segments = []
    combined_text_parts = []
    confidences = []

    for box, text, conf in detections:
        cleaned = re.sub(r"[^A-Za-z0-9]", "", text).upper()
        if not cleaned:
            continue
        segments.append({"text": cleaned, "confidence": float(conf), "box": box})
        combined_text_parts.append(cleaned)
        confidences.append(float(conf))

    if not combined_text_parts:
        result["error"] = "OCR detected shapes but no readable alphanumeric text."
        return result

    result["raw_text"] = "".join(combined_text_parts)
    result["confidence"] = round(sum(confidences) / len(confidences), 4)
    result["segments"] = segments
    result["success"] = True
    return result
