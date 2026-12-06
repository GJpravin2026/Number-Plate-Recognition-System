# Viva Questions & Answers

## General / Concept Questions

**1. What is ANPR and where is it used?**
Automatic Number Plate Recognition is a technology that uses image
processing and OCR to automatically read vehicle registration plates.
It is used in toll collection, parking management, traffic law
enforcement, and vehicle access control systems.

**2. What is the difference between image processing and OCR/AI in this project?**
Image processing (OpenCV) handles locating, cropping, and cleaning the
plate region — purely mathematical operations on pixel data, no
learning involved. OCR (EasyOCR) is a trained deep-learning model that
recognises characters from the cleaned image — this is the AI
component.

**3. Why did you separate `image_processor.py` and `ocr_service.py` into different files?**
To follow separation of concerns: classical CV logic and AI/OCR logic
are conceptually different, tested differently, and this makes it easy
to swap either component later (e.g. replacing the detector with a
YOLO model) without touching the OCR code.

**4. Why EasyOCR instead of Tesseract?**
EasyOCR is pure Python and pip-installable with no separate system
binary required, which makes setup simpler and more portable across
Windows/Mac/Linux. It also uses a deep-learning model rather than
Tesseract's more traditional recognition pipeline, aligning with the
project's "AI" focus.

**5. Does this system guarantee 100% accurate plate reading?**
No. Accuracy depends on image quality, lighting, plate condition, and
angle. The system reports a confidence score and clearly distinguishes
successful vs failed recognitions rather than claiming perfect accuracy.

## Computer Vision / OpenCV Questions

**6. How does the system locate the number plate in an image?**
It first applies a Haar Cascade classifier
(`haarcascade_russian_plate_number.xml`, shipped with OpenCV) to find
plate-like rectangular regions. If that fails, it falls back to a
contour-based method: Canny edge detection followed by filtering
contours by aspect ratio typical of a number plate (roughly 2:1 to 6:1
width-to-height).

**7. What is a Haar Cascade classifier?**
It is a machine-learning-based object detection method that uses a
cascade of simple features (trained via AdaBoost on positive/negative
image samples) to quickly identify regions likely to contain a
specific object — here, a rectangular plate-like region.

**8. Why is a fallback contour-based method needed?**
The Haar cascade used is a general pretrained model and may not detect
every plate, especially at unusual angles or lighting. The contour
fallback increases the chance of finding *some* plate-like region when
the cascade fails.

**9. What preprocessing steps are applied before OCR, and why?**
Resizing (upscale small crops for better character resolution),
grayscale conversion (simplifies data for OCR), denoising
(fastNlMeansDenoising, removes sensor noise), CLAHE contrast
enhancement (improves visibility of characters in poor lighting), and
adaptive thresholding (binarises the image into clean black/white,
which OCR engines handle well).

**10. What is CLAHE and why use it over simple histogram equalization?**
CLAHE (Contrast Limited Adaptive Histogram Equalization) enhances
contrast in local regions of the image rather than globally, which
avoids over-amplifying noise in already-bright or already-dark areas —
producing more even, readable results than plain histogram equalization.

**11. Why adaptive thresholding instead of a single global threshold?**
Plate images often have uneven lighting across the region. Adaptive
thresholding computes a different threshold for each local neighbourhood
of pixels, so it copes better with shadows/glare than one fixed global
cutoff value would.

**12. What does `cv2.morphologyEx` with `MORPH_OPEN` do in this project?**
It performs an erosion followed by a dilation, which removes small
noise speckles from the binarised image without significantly
distorting the shape of the actual characters.

## OCR / AI Questions

**13. How does EasyOCR recognise text?**
EasyOCR uses a two-stage deep learning pipeline: a text detection
network (based on CRAFT) to find text regions, followed by a text
recognition network (CRNN-style, combining a CNN feature extractor
with an RNN/CTC decoder) to convert each detected region into
characters.

**14. What does the "confidence" score represent?**
It is the OCR model's own estimated probability (0 to 1) that its
character prediction for a given text segment is correct. This project
averages the confidence across all detected text segments for a plate.

**15. Why is a singleton pattern used for the EasyOCR Reader object?**
Creating an EasyOCR Reader loads the underlying neural network weights
into memory, which is a relatively slow operation. Creating it once and
reusing it for every request avoids reloading the model on every image,
which would make the app unacceptably slow.

**16. What would happen if EasyOCR's models aren't downloaded yet when the app runs?**
The first call to the OCR service will trigger an automatic download of
the pretrained model weights (requires internet once); the pipeline
handles this gracefully and reports a clear error message in the UI if
initialisation fails (e.g. no internet on first run).

**17. Can this project run without a GPU?**
Yes — `OCR_GPU = False` in `config.py` runs EasyOCR on CPU, which is
slower per-image but requires no CUDA/GPU setup, making it suitable for
a normal laptop.

## Validation Logic Questions

**18. What format does the validator check for?**
The standard Indian civilian plate format: 2 letters (state/UT code),
1-2 digits (RTO code), 1-3 letters (series code), and 1-4 digits
(unique number) — e.g. "TN 01 AB 1234". It also recognises the newer
BH-series format (e.g. "22 BH 1234 AB").

**19. Is the validator itself AI-based?**
No — it is plain rule-based regex pattern matching plus a lookup table
of official Indian state/UT codes. It performs no learning and makes no
probabilistic decisions.

**20. What happens if OCR reads a plate that is not in a recognised format?**
The record is still saved with the raw recognised text, but
`is_valid_indian_plate` is set to False and the UI shows a
"does not match a standard Indian plate format" warning instead of a
green valid badge.

## Web Application / Architecture Questions

**21. Why use Flask Blueprints in this project?**
Blueprints let each feature area (dashboard, upload, camera, history,
analytics, export, settings) live in its own route file, keeping
`app.py` small and the codebase modular and easier to maintain/extend.

**22. Why SQLite instead of MySQL/PostgreSQL?**
SQLite is a file-based database requiring no separate server
installation or configuration, which makes the project easy to run on
any machine (including a plain laptop for a demo) with zero extra setup.

**23. How does the live camera feature work technically?**
The Flask server itself opens the webcam using OpenCV's
`VideoCapture`. A `/video_feed` route streams frames continuously as
MJPEG (`multipart/x-mixed-replace`) so the browser can display them in
a normal `<img>` tag without needing WebRTC. A separate
`/api/camera/capture` endpoint grabs one current frame on demand and
runs the full recognition pipeline on it.

**24. How is CSV/Excel export implemented?**
The `export_service.py` module loads all detection records with
pandas, builds a formatted DataFrame, and either writes it to CSV
(`DataFrame.to_csv`) or to an Excel file using `pandas.ExcelWriter`
with the `openpyxl` engine, including auto-sized column widths.

**25. How does dark mode work?**
CSS custom properties (`--bg`, `--text-main`, etc.) are defined for
both `[data-theme="light"]` (default) and `[data-theme="dark"]`. A
small JavaScript toggle switches the `data-theme` attribute on the
`<html>` element and remembers the choice in `localStorage` so it
persists across page loads.

**26. How would you scale this system for production use (e.g. a real toll booth)?**
Move the database to a production-grade RDBMS (PostgreSQL/MySQL),
replace the Haar-cascade detector with a trained deep-learning plate
detector, run OCR on a GPU-backed server, add authentication/roles, and
deploy behind a proper WSGI server (e.g. Gunicorn) instead of Flask's
development server.

**27. What are the main limitations of your project, honestly speaking?**
Plate detection uses a general pretrained Haar cascade rather than a
model trained specifically on Indian plates, so detection can fail on
unusual angles/lighting. OCR accuracy varies with image quality. The
validator does not cover every special plate category. Overall
accuracy is not benchmarked against a large labelled dataset — these
are all acknowledged directly in the project report rather than hidden.

**28. Why did you choose to build this as a web app instead of a desktop app?**
A Flask web app is accessible from any device with a browser on the
same network, easier to demo, and separates the UI cleanly from the
backend logic — while still being simple enough to run locally for a
college project without needing actual web hosting.
