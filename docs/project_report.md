# Project Report: Number Plate Character Recognition System using AI and OCR

*(This content is written so it can be pasted into a formal report template — adjust headings/numbering to your college's format.)*

## 1. Abstract

Automatic Number Plate Recognition (ANPR) is a widely used computer
vision application in traffic monitoring, parking automation, and
vehicle access control. This project implements an end-to-end web-based
ANPR system that accepts a vehicle photograph (via file upload or a
live webcam), locates the number plate region using classical OpenCV
techniques, enhances the cropped region for readability, and applies
an AI-based Optical Character Recognition engine (EasyOCR) to extract
the plate's alphanumeric text. The extracted text is validated against
the standard Indian vehicle registration plate format and the result,
along with a confidence score, is stored in a SQLite database. The
system provides a dashboard, searchable history, analytics charts, and
CSV/Excel export, all delivered through a Flask web application with a
responsive, dark-mode-capable interface.

## 2. Introduction

Manually reading and logging vehicle number plates is slow and
error-prone at scale. ANPR systems automate this using a combination
of image processing and character recognition. This project focuses on
building a practical, locally-runnable ANPR pipeline that a student can
demonstrate on a normal laptop without specialised hardware, while
still using genuine AI/deep-learning based OCR rather than a purely
rule-based text extraction method.

## 3. Objectives

1. Detect the number plate region in a vehicle image using OpenCV.
2. Preprocess the cropped plate region to maximise OCR readability.
3. Recognise plate characters using a deep-learning OCR engine.
4. Validate recognised text against Indian plate formatting rules.
5. Persist every recognition attempt with metadata in a database.
6. Provide a live-webcam recognition mode in addition to file upload.
7. Present results through a dashboard with statistics and charts.
8. Allow searching, filtering, and deleting historical records.
9. Support exporting recorded data to CSV and Excel.

## 4. System Architecture

The system follows a layered architecture:

```
Browser (HTML/CSS/JS + Chart.js)
        |
        v
Flask Routes (Blueprints) -- thin controllers, one per feature area
        |
        v
Service Layer:
    image_processor.py   -> OpenCV: plate localisation + preprocessing
    ocr_service.py        -> EasyOCR: AI character recognition
    validator.py           -> Rule-based Indian plate format validation
    recognition_pipeline.py-> Orchestrates the above in sequence
    db_service.py          -> SQLite persistence
    export_service.py      -> CSV/Excel generation
    camera_service.py      -> Webcam capture + MJPEG streaming
        |
        v
SQLite Database (data/plates.db)
```

This separation means the "AI" component (EasyOCR) is isolated from
the "classical CV" component (OpenCV), which is important both for
maintainability and for clearly explaining the system's design in a
viva.

## 5. Methodology / Workflow

1. **Image acquisition** — the user either uploads a JPG/PNG/BMP photo
   or captures a frame from a live webcam feed.
2. **Plate region detection (OpenCV)** — a Haar Cascade classifier
   (`haarcascade_russian_plate_number.xml`, shipped with OpenCV) is
   first applied to locate a plate-like rectangular region. If the
   cascade finds nothing, a contour-based fallback (Canny edge
   detection + contour filtering by aspect ratio) is used instead.
3. **Cropping** — the detected bounding box is cropped out of the
   original image, with a small margin added.
4. **Preprocessing (OpenCV)** — the cropped region is resized,
   converted to grayscale, denoised (Non-Local Means), contrast
   enhanced (CLAHE), and binarised (adaptive thresholding) to produce
   a clean, high-contrast image optimised for OCR.
5. **Character recognition (EasyOCR / AI)** — the preprocessed image is
   passed to EasyOCR, a PyTorch-based deep-learning OCR engine that
   performs text detection and recognition, returning the read text
   segments and per-segment confidence scores.
6. **Validation (rule-based)** — the combined OCR text is cleaned
   (uppercased, non-alphanumeric characters stripped) and matched
   against a regex describing the standard Indian plate format
   (2 letters state code + 1-2 digit RTO code + 1-3 letter series +
   1-4 digit number), plus a secondary pattern for BH-series plates.
7. **Persistence** — the plate text, confidence, validity flag, state
   code, source (upload/webcam), detection method, and image paths are
   stored in the `detections` table of the SQLite database.
8. **Presentation** — the dashboard, history, and analytics pages query
   this table to render statistics, tables, and Chart.js visualisations.

## 6. Modules Description

| Module | Responsibility |
|---|---|
| `image_processor.py` | Plate detection, cropping, OpenCV preprocessing |
| `ocr_service.py` | EasyOCR initialisation and text recognition |
| `validator.py` | Indian state-code database and plate regex validation |
| `recognition_pipeline.py` | End-to-end orchestration of the above stages |
| `camera_service.py` | OpenCV VideoCapture management and MJPEG streaming |
| `db_service.py` | All SQLite queries (insert, search, stats, delete) |
| `export_service.py` | Pandas/OpenPyXL-based CSV and Excel generation |
| Flask blueprints (`routes/`) | HTTP endpoints tying UI to services |

## 7. Database Design

Single table `detections` (see `database/schema.sql`):

| Column | Type | Description |
|---|---|---|
| id | INTEGER PK | Auto-increment record id |
| plate_number | TEXT | Cleaned OCR text (e.g. "TN01AB1234") |
| raw_ocr_text | TEXT | Unprocessed OCR output |
| confidence | REAL | Average OCR confidence (0-1) |
| is_valid_indian_plate | INTEGER | 1 if it matches a known format |
| state_code | TEXT | 2-letter state/UT code if recognised |
| source | TEXT | 'upload' or 'webcam' |
| status | TEXT | 'Success' or 'Failed' |
| original_image_path | TEXT | Path to the original image |
| cropped_image_path | TEXT | Path to the cropped plate image |
| processed_image_path | TEXT | Path to the OCR-ready processed image |
| detection_method | TEXT | 'haar_cascade' or 'contour_fallback' |
| created_at | TEXT | ISO-format timestamp |

## 8. Results

The system successfully:
- Detects and crops plate regions from clear vehicle photographs.
- Produces a cleaned, high-contrast image suitable for OCR.
- Recognises plate text with EasyOCR, reporting a confidence score.
- Correctly validates well-formed Indian plates and flags malformed or
  unrecognised text.
- Logs every attempt (success or failure) for later review.
- Exports full history to CSV/Excel and visualises trends via charts.

Recognition accuracy in informal testing is strongly correlated with
photo quality — sharp, front-facing, well-lit images with a large,
clean plate produce the most reliable results (see Limitations).

## 9. Limitations

- Plate detection relies on a general-purpose Haar cascade plus a
  classical contour heuristic rather than a plate-specific trained deep
  learning detector (e.g. YOLO); it can miss plates at extreme angles,
  poor lighting, or very small scale within the frame.
- OCR accuracy degrades with blur, glare, non-standard fonts, or
  damaged/dirty plates.
- The validator only recognises the standard civilian format and the
  BH-series format; it does not cover every special plate type
  (diplomatic, temporary, VIP, defense, etc.).
- The live camera feature requires a webcam physically attached to the
  machine running the Flask server.
- The system is not evaluated against a large, labelled benchmark
  dataset; reported "success rate" reflects whether text was extracted
  at all, not verified ground-truth accuracy.

## 10. Future Scope

- Replace the Haar-cascade detector with a trained deep-learning
  object detector (e.g. YOLOv8) fine-tuned specifically on Indian
  number plates for more robust localisation.
- Add multi-frame voting for the live camera mode (combine OCR results
  across several consecutive frames to improve reliability).
- Integrate with a vehicle-registration lookup API for further
  validation beyond format checking.
- Add user authentication and role-based access for a production-style
  deployment.
- Deploy the OCR component to a GPU-backed server for faster inference
  at scale.

## 11. Conclusion

This project demonstrates a complete, practical ANPR pipeline by
combining classical image processing (OpenCV) with modern AI-based OCR
(EasyOCR), wrapped in a full-featured Flask web application with a
database, analytics, and export capabilities. It illustrates how
classical computer vision and deep learning can be combined
effectively, each handling the part of the problem it is best suited
for, while being transparent about the system's accuracy limitations.
