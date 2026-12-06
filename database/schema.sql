-- schema.sql
-- Database schema for the Number Plate Character Recognition System

CREATE TABLE IF NOT EXISTS detections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plate_number TEXT,                 -- Cleaned plate text ("" if OCR failed)
    raw_ocr_text TEXT,                 -- Unprocessed OCR output for debugging
    confidence REAL DEFAULT 0,         -- OCR confidence, 0.0 - 1.0
    is_valid_indian_plate INTEGER DEFAULT 0,  -- 1/0 boolean
    state_code TEXT,                   -- e.g. "TN", "KA", "" if unknown
    source TEXT NOT NULL,              -- 'upload' or 'webcam'
    status TEXT NOT NULL,              -- 'Success' or 'Failed'
    original_image_path TEXT,
    cropped_image_path TEXT,
    processed_image_path TEXT,
    detection_method TEXT,             -- 'haar_cascade' or 'contour_fallback'
    created_at TEXT NOT NULL           -- ISO timestamp
);

CREATE INDEX IF NOT EXISTS idx_detections_created_at ON detections (created_at);
CREATE INDEX IF NOT EXISTS idx_detections_plate_number ON detections (plate_number);
CREATE INDEX IF NOT EXISTS idx_detections_status ON detections (status);
