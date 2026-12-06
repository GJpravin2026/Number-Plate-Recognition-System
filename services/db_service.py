"""
db_service.py
-------------
All SQLite database access for the project lives here. Keeping the SQL
in one module (the "service layer") keeps the Flask route files thin
and makes it easy to swap SQLite for another database later.
"""

import sqlite3
import os
from datetime import datetime, timedelta
from config import Config

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "database", "schema.sql")


def get_connection():
    """Return a new SQLite connection with row access by column name."""
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the database file and tables if they do not already exist."""
    os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)
    conn = get_connection()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


def insert_detection(record: dict) -> int:
    """
    Insert a new detection record.
    `record` keys must match the `detections` table columns
    (missing keys default to None / 0).
    Returns the new row id.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO detections (
            plate_number, raw_ocr_text, confidence, is_valid_indian_plate,
            state_code, source, status, original_image_path,
            cropped_image_path, processed_image_path, detection_method, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record.get("plate_number", ""),
            record.get("raw_ocr_text", ""),
            record.get("confidence", 0.0),
            1 if record.get("is_valid_indian_plate") else 0,
            record.get("state_code", ""),
            record.get("source", "upload"),
            record.get("status", "Failed"),
            record.get("original_image_path", ""),
            record.get("cropped_image_path", ""),
            record.get("processed_image_path", ""),
            record.get("detection_method", ""),
            record.get("created_at", datetime.now().isoformat(timespec="seconds")),
        ),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def get_all_detections(search: str = "", status_filter: str = "", source_filter: str = "",
                        limit: int = 500, offset: int = 0):
    """Fetch detections, newest first, with optional search/filter."""
    conn = get_connection()
    query = "SELECT * FROM detections WHERE 1=1"
    params = []

    if search:
        query += " AND plate_number LIKE ?"
        params.append(f"%{search.upper()}%")
    if status_filter:
        query += " AND status = ?"
        params.append(status_filter)
    if source_filter:
        query += " AND source = ?"
        params.append(source_filter)

    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_detection_by_id(detection_id: int):
    conn = get_connection()
    row = conn.execute("SELECT * FROM detections WHERE id = ?", (detection_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_detection(detection_id: int) -> bool:
    conn = get_connection()
    cur = conn.execute("DELETE FROM detections WHERE id = ?", (detection_id,))
    conn.commit()
    deleted = cur.rowcount > 0
    conn.close()
    return deleted


def delete_all_detections():
    conn = get_connection()
    conn.execute("DELETE FROM detections")
    conn.commit()
    conn.close()


def get_dashboard_stats():
    """Aggregate stats used by the dashboard cards + charts."""
    conn = get_connection()

    total = conn.execute("SELECT COUNT(*) AS c FROM detections").fetchone()["c"]
    success = conn.execute("SELECT COUNT(*) AS c FROM detections WHERE status='Success'").fetchone()["c"]
    failed = conn.execute("SELECT COUNT(*) AS c FROM detections WHERE status='Failed'").fetchone()["c"]
    success_rate = round((success / total) * 100, 1) if total else 0.0

    upload_count = conn.execute("SELECT COUNT(*) AS c FROM detections WHERE source='upload'").fetchone()["c"]
    webcam_count = conn.execute("SELECT COUNT(*) AS c FROM detections WHERE source='webcam'").fetchone()["c"]

    # Last 7 days daily success/failure counts for the line chart
    daily = []
    for i in range(6, -1, -1):
        day = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        day_success = conn.execute(
            "SELECT COUNT(*) AS c FROM detections WHERE status='Success' AND created_at LIKE ?",
            (f"{day}%",),
        ).fetchone()["c"]
        day_failed = conn.execute(
            "SELECT COUNT(*) AS c FROM detections WHERE status='Failed' AND created_at LIKE ?",
            (f"{day}%",),
        ).fetchone()["c"]
        daily.append({"date": day, "success": day_success, "failed": day_failed})

    # Most frequently detected plates
    top_plates = conn.execute(
        """
        SELECT plate_number, COUNT(*) AS cnt
        FROM detections
        WHERE plate_number != '' AND status = 'Success'
        GROUP BY plate_number
        ORDER BY cnt DESC
        LIMIT 5
        """
    ).fetchall()

    recent = conn.execute(
        "SELECT * FROM detections ORDER BY created_at DESC LIMIT 5"
    ).fetchall()

    conn.close()

    return {
        "total": total,
        "success": success,
        "failed": failed,
        "success_rate": success_rate,
        "upload_count": upload_count,
        "webcam_count": webcam_count,
        "daily": daily,
        "top_plates": [dict(r) for r in top_plates],
        "recent": [dict(r) for r in recent],
    }


def get_analytics_data():
    """Broader stats used by the Analytics page."""
    conn = get_connection()

    by_state = conn.execute(
        """
        SELECT COALESCE(NULLIF(state_code, ''), 'Unknown') AS state_code, COUNT(*) AS cnt
        FROM detections
        GROUP BY state_code
        ORDER BY cnt DESC
        """
    ).fetchall()

    confidence_buckets = conn.execute(
        """
        SELECT
            SUM(CASE WHEN confidence >= 0.9 THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN confidence >= 0.6 AND confidence < 0.9 THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN confidence < 0.6 AND confidence > 0 THEN 1 ELSE 0 END) AS low
        FROM detections
        """
    ).fetchone()

    monthly = conn.execute(
        """
        SELECT substr(created_at, 1, 7) AS month,
               SUM(CASE WHEN status='Success' THEN 1 ELSE 0 END) AS success,
               SUM(CASE WHEN status='Failed' THEN 1 ELSE 0 END) AS failed
        FROM detections
        GROUP BY month
        ORDER BY month ASC
        """
    ).fetchall()

    conn.close()
    return {
        "by_state": [dict(r) for r in by_state],
        "confidence_buckets": dict(confidence_buckets) if confidence_buckets else {},
        "monthly": [dict(r) for r in monthly],
    }
