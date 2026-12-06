# Number Plate Character Recognition System using AI and OCR

A full-stack college project that detects vehicle number plates in
uploaded photos or a live webcam feed, reads the plate characters using
an AI-based OCR engine, validates the result against Indian vehicle
registration plate formats, and stores/analyses every recognition
attempt in a local database.

---

## 1. Tech Stack

| Layer            | Technology                                   |
|-------------------|-----------------------------------------------|
| Backend framework | Python 3 + Flask                              |
| Image processing  | OpenCV (classical CV — detection & cleanup)   |
| Character recognition (AI) | EasyOCR (deep-learning OCR, PyTorch-based) |
| Numerical ops     | NumPy                                          |
| Database          | SQLite (file-based, zero setup)                |
| Data export       | Pandas + OpenPyXL (CSV / Excel)                |
| Frontend          | HTML, CSS, vanilla JavaScript, Bootstrap-style custom CSS |
| Charts            | Chart.js                                       |

**Important distinction (this matters for the viva):**
- **OpenCV** (`services/image_processor.py`) does only classical, non-AI
  image processing: locating a candidate plate region (Haar cascade +
  contour fallback), cropping it, and cleaning it up (grayscale,
  denoising, contrast, thresholding).
- **EasyOCR** (`services/ocr_service.py`) is the only AI/deep-learning
  component — it performs the actual character recognition on the
  cleaned-up plate image.
- **Validation** (`services/validator.py`) is plain rule-based regex
  matching against Indian plate formats — not AI.

---

## 2. Project Structure

```
npr_system/
├── app.py                      # Flask entry point / application factory
├── config.py                   # Paths, thresholds, camera index, etc.
├── requirements.txt
├── README.md
│
├── database/
│   └── schema.sql               # SQLite table definition
│
├── services/                    # Business logic (kept out of routes)
│   ├── db_service.py             # All SQL queries
│   ├── image_processor.py        # OpenCV: detect / crop / preprocess
│   ├── ocr_service.py            # EasyOCR wrapper (AI)
│   ├── validator.py              # Indian plate format validation
│   ├── recognition_pipeline.py   # Orchestrates the full flow
│   ├── camera_service.py         # Webcam capture + MJPEG streaming
│   └── export_service.py         # CSV / Excel export
│
├── routes/                      # Flask blueprints (thin controllers)
│   ├── dashboard_routes.py
│   ├── upload_routes.py
│   ├── camera_routes.py
│   ├── history_routes.py
│   ├── analytics_routes.py
│   ├── export_routes.py
│   └── settings_routes.py
│
├── templates/                   # Jinja2 HTML templates
│   ├── base.html                 # Sidebar + topbar shell (all pages extend this)
│   ├── dashboard.html
│   ├── upload.html
│   ├── live_camera.html
│   ├── history.html
│   ├── _history_table.html       # Reusable table partial
│   ├── analytics.html
│   ├── export.html
│   └── settings.html
│
├── static/
│   ├── css/style.css              # All styling incl. dark mode
│   ├── js/                        # common.js, upload.js, camera.js, history.js
│   ├── uploads/                   # Original uploaded/captured images (runtime)
│   ├── processed/                 # Cropped/annotated/processed images (runtime)
│   └── exports/                   # Generated CSV/Excel files (runtime)
│
├── data/
│   └── plates.db                  # SQLite database (created automatically)
│
└── docs/
    ├── project_report.md          # Ready-to-use project report content
    └── viva_questions.md          # 25+ viva Q&A
```

---

## 3. Installation on Windows (VS Code)

### Step 1 — Install Python
Download Python 3.10 or 3.11 from python.org (avoid the Microsoft Store
version). During install, tick **"Add python.exe to PATH"**.

### Step 2 — Open the project in VS Code
```
File → Open Folder → select the extracted "npr_system" folder
```

### Step 3 — Open a terminal in VS Code
```
Terminal → New Terminal   (make sure it opens PowerShell or Command Prompt)
```

### Step 4 — Create and activate a virtual environment
```powershell
python -m venv venv
venv\Scripts\activate
```
You should now see `(venv)` at the start of the terminal line.

### Step 5 — Upgrade pip
```powershell
python -m pip install --upgrade pip
```

### Step 6 — Install dependencies
```powershell
pip install -r requirements.txt
```
This step downloads PyTorch and EasyOCR's model files and can take
**10–20 minutes** on the first run depending on your internet speed —
this is normal (see OCR Setup below).

### Step 7 — Run the application
```powershell
python app.py
```

### Step 8 — Open the app
Open a browser and go to:
```
http://127.0.0.1:5000
```

---

## 4. OCR Setup Notes (EasyOCR)

- EasyOCR automatically downloads its pretrained detection and
  recognition model weights (~100 MB total) the **first time** the
  reader is initialised (i.e. the first time you upload an image or
  capture a webcam frame). This requires an internet connection once;
  after that, the models are cached locally
  (`~/.EasyOCR/model` on Windows: `C:\Users\<you>\.EasyOCR\model`) and
  no internet is needed to run OCR again.
- The app runs EasyOCR in **CPU mode by default** (`OCR_GPU = False`
  in `config.py`), so it works on a normal laptop with no dedicated GPU.
  CPU inference is slower (a few seconds per image) but requires no
  extra driver setup.
- If you have an NVIDIA GPU and a CUDA-enabled PyTorch build installed,
  you can set `OCR_GPU = True` in `config.py` for faster recognition.
- The Haar cascade file used for plate-region detection
  (`haarcascade_russian_plate_number.xml`) ships **inside** the
  `opencv-python` package — no separate download is required for it.

---

## 5. Troubleshooting

| Problem | Likely Cause / Fix |
|---|---|
| `ModuleNotFoundError: No module named 'cv2'` | Run `pip install -r requirements.txt` inside the activated virtual environment. |
| App starts but OCR always fails with an initialisation error | First run needs internet access to download EasyOCR's model weights. Check your connection and try again. |
| `pip install` fails on `torch` | Make sure you're using 64-bit Python 3.9–3.11. Very new Python versions (3.12+) sometimes lack prebuilt PyTorch wheels — install Python 3.11 instead. |
| Live camera says "Could not access a webcam" | Close any other app (Zoom, Teams, other browser tab) that might already be using the webcam. Also check Windows camera privacy settings allow desktop apps to use the camera. |
| Live camera works but is slow / laggy | This is expected on CPU-only machines — the MJPEG preview itself is lightweight, but capturing + OCR takes a couple of seconds per capture; this is normal. |
| Port 5000 already in use | Another process is using port 5000. Either stop that process, or change `port=5000` to another port (e.g. `5050`) in the last line of `app.py`. |
| Uploaded image gives "No number plate region could be located" | The Haar cascade + contour fallback are heuristic, not a trained deep-learning detector — they work best on a clear, front/rear-facing, well-lit photo of the vehicle where the plate is reasonably large in the frame. Very angled, blurry, or tiny plates may not be found. |
| OCR reads garbled/incorrect characters | Low-resolution, glare, dirt on the plate, or an unusual font can all reduce OCR accuracy — this system does not claim 100% accuracy (see Section 6). |
| Excel/CSV export button does nothing | Make sure at least one detection exists in the database first — the export endpoints return an error if there are zero records. |

---

## 6. Accuracy Disclaimer

This project is built for **educational demonstration purposes**. It
does **not** guarantee 100% accurate plate detection or character
recognition. Accuracy depends on:
- Image resolution, lighting, and angle
- Plate condition (dirt, damage, non-standard fonts, decorative borders)
- Distance/size of the plate within the frame
- Whether the plate follows the standard Indian format the validator
  recognises

The dashboard's "Success Rate" reflects how many attempts the system
was able to read *some* text from — not a guarantee that the reading
is correct.

---

## 7. Demo Procedure (Suggested Order for a Viva/Presentation)

1. **Start the app** (`python app.py`) and open the Dashboard — point
   out the summary cards (all zero on a fresh database).
2. **Go to Upload Image** — upload a clear photo of a vehicle with a
   visible number plate. Show the 3-image result panel: original
   (with green detection box), cropped plate, and the
   black-and-white preprocessed image — explain this is all OpenCV,
   no AI yet.
3. Point at the recognised plate text and confidence score — explain
   this came from EasyOCR (the AI stage), and the green/red "Valid
   Indian plate" badge came from the separate rule-based validator.
4. **Go to Live Camera** — click Start Camera, show the live feed,
   hold up a plate (or a printed plate photo) to the webcam, click
   Capture & Recognize, and show the result appearing on the right.
5. **Go to History** — show the new records appearing, demonstrate
   search by plate text, filter by status/source, and delete a record.
6. **Go to Analytics** — show the monthly success/failure chart,
   confidence distribution donut, and state-wise bar chart.
7. **Go to Export** — download the CSV and Excel files and open one
   to show the exported columns.
8. **Go to Settings** — show the current configuration and mention the
   accuracy disclaimer.
9. Toggle **dark mode** from the top bar to show responsive theming.

---

## 8. Project Report Content & Viva Questions

See:
- `docs/project_report.md` — ready-to-adapt report sections (abstract,
  objectives, system architecture, methodology, results, limitations,
  future scope, conclusion).
- `docs/viva_questions.md` — 25+ likely viva questions with model answers.

---

## 9. License / Academic Use

This project is provided as an educational template. Replace or extend
any module (e.g. swap the Haar-cascade detector for a YOLO-based plate
detector) as a natural "future work" extension for a more advanced
submission.
