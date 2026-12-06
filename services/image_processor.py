"""
image_processor.py
-------------------
Pure OpenCV / NumPy image processing. This module is responsible ONLY
for classical computer-vision work:

    1. Locating a candidate number-plate region in a vehicle photo.
    2. Cropping that region out.
    3. Cleaning up the cropped region (grayscale, contrast, thresholding,
       noise removal) so the OCR engine has the best possible input.

No AI/text-recognition happens in this file — that is intentionally
kept separate in `ocr_service.py` so the two concerns (classical CV vs.
learned OCR/AI) are never mixed together.

Detection strategy (2-stage, no deep learning model required so the
project runs on a plain Windows laptop with no GPU):

    Stage 1: Haar Cascade classifier ("haarcascade_russian_plate_number.xml"
             shipped with opencv-python). This cascade is trained to find
             rectangular plate-like regions and works reasonably well on
             many plate layouts including Indian plates, though it is not
             perfect.

    Stage 2: Contour-based fallback. If the cascade finds nothing (or the
             photo is too different from the cascade's training data), we
             fall back to a classical pipeline: edge detection -> contour
             extraction -> filter contours by aspect ratio typical of a
             number plate (roughly 2:1 to 5:1 width:height).

This two-stage approach is explained in the README/report as a limitation:
it is a heuristic, not a trained deep-learning detector, and will not
locate every plate in every lighting condition/angle.
"""

import cv2
import numpy as np
import os


def _get_cascade_path(cascade_name: str) -> str:
    """Locate the Haar cascade XML shipped inside the installed opencv-python package."""
    return os.path.join(cv2.data.haarcascades, cascade_name)


def detect_plate_region(image: np.ndarray, cascade_name: str = "haarcascade_russian_plate_number.xml"):
    """
    Attempt to find a number-plate bounding box in `image` (BGR, as read by cv2.imread).

    Returns:
        (x, y, w, h, method) if a region was found, where `method` is
        'haar_cascade' or 'contour_fallback'.
        (None, None, None, None, None) if nothing could be located.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # ---- Stage 1: Haar Cascade ----
    cascade_path = _get_cascade_path(cascade_name)
    if os.path.exists(cascade_path):
        plate_cascade = cv2.CascadeClassifier(cascade_path)
        if not plate_cascade.empty():
            plates = plate_cascade.detectMultiScale(
                gray, scaleFactor=1.05, minNeighbors=4, minSize=(60, 20)
            )
            if len(plates) > 0:
                # Choose the largest detected region (most likely the real plate)
                x, y, w, h = max(plates, key=lambda r: r[2] * r[3])
                # Add a small margin around the box, clipped to image bounds
                margin_x, margin_y = int(w * 0.05), int(h * 0.15)
                x = max(0, x - margin_x)
                y = max(0, y - margin_y)
                w = min(image.shape[1] - x, w + 2 * margin_x)
                h = min(image.shape[0] - y, h + 2 * margin_y)
                return x, y, w, h, "haar_cascade"

    # ---- Stage 2: Contour-based fallback ----
    box = _contour_fallback_detection(gray)
    if box is not None:
        x, y, w, h = box
        return x, y, w, h, "contour_fallback"

    return None, None, None, None, None


def _contour_fallback_detection(gray: np.ndarray):
    """
    Classical edge/contour heuristic for locating a plate-like rectangle
    when the Haar cascade fails to find anything.
    """
    blurred = cv2.bilateralFilter(gray, 11, 17, 17)
    edged = cv2.Canny(blurred, 30, 200)

    contours, _ = cv2.findContours(edged.copy(), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:15]

    img_h, img_w = gray.shape[:2]

    best_box = None
    best_score = -1

    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if h == 0:
            continue
        aspect_ratio = w / float(h)
        area = w * h
        area_ratio = area / float(img_w * img_h)

        # Number plates are wide rectangles; filter unrealistic shapes/sizes.
        if 2.0 <= aspect_ratio <= 6.0 and 0.005 <= area_ratio <= 0.35:
            # Prefer larger candidate regions that still fit the aspect ratio
            score = area
            if score > best_score:
                best_score = score
                best_box = (x, y, w, h)

    return best_box


def crop_region(image: np.ndarray, x: int, y: int, w: int, h: int) -> np.ndarray:
    """Simple safe crop with bounds checking."""
    h_img, w_img = image.shape[:2]
    x2, y2 = min(x + w, w_img), min(y + h, h_img)
    x, y = max(0, x), max(0, y)
    return image[y:y2, x:x2]


def preprocess_for_ocr(cropped_bgr: np.ndarray) -> np.ndarray:
    """
    Classical OpenCV preprocessing pipeline to maximise OCR accuracy:
        1. Resize up (OCR engines perform better on larger text)
        2. Convert to grayscale
        3. Denoise
        4. Improve contrast (CLAHE)
        5. Adaptive threshold (binarisation)

    Returns a processed BGR image (converted back from binary so it can
    be saved/displayed alongside the original), while OCR is actually run
    on the grayscale/binary intermediate for best accuracy.
    """
    if cropped_bgr is None or cropped_bgr.size == 0:
        raise ValueError("Cannot preprocess an empty image region")

    # 1. Upscale small crops
    h, w = cropped_bgr.shape[:2]
    scale = 2 if max(h, w) < 400 else 1
    resized = cv2.resize(cropped_bgr, (w * scale, h * scale), interpolation=cv2.INTER_CUBIC)

    # 2. Grayscale
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)

    # 3. Denoise
    denoised = cv2.fastNlMeansDenoising(gray, h=10)

    # 4. Contrast enhancement (CLAHE)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    contrast = clahe.apply(denoised)

    # 5. Adaptive threshold for a clean black/white plate image
    binary = cv2.adaptiveThreshold(
        contrast, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15
    )

    # Light morphological cleanup to remove small speckle noise
    kernel = np.ones((2, 2), np.uint8)
    cleaned = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)

    # Convert back to BGR so the processed image can be saved/viewed like a normal photo
    processed_bgr = cv2.cvtColor(cleaned, cv2.COLOR_GRAY2BGR)
    return processed_bgr


def draw_detection_box(image: np.ndarray, x: int, y: int, w: int, h: int, label: str = "") -> np.ndarray:
    """Draw a bounding box (and optional label) on a copy of the image for visual display."""
    annotated = image.copy()
    cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 200, 0), 3)
    if label:
        cv2.putText(
            annotated, label, (x, max(0, y - 10)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 0), 2, cv2.LINE_AA
        )
    return annotated
