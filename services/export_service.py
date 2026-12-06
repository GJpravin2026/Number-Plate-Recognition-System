"""
export_service.py
------------------
Exports detection history to CSV or Excel (.xlsx) using pandas + openpyxl.
"""

import os
import pandas as pd
from datetime import datetime
from config import Config


COLUMN_ORDER = [
    "id", "plate_number", "display_plate", "confidence_percent", "is_valid_indian_plate",
    "state_code", "source", "status", "detection_method", "created_at",
]


def _prepare_dataframe(records: list) -> pd.DataFrame:
    rows = []
    for r in records:
        rows.append({
            "id": r.get("id"),
            "plate_number": r.get("plate_number", ""),
            "display_plate": r.get("plate_number", ""),
            "confidence_percent": round(float(r.get("confidence", 0)) * 100, 2),
            "is_valid_indian_plate": "Yes" if r.get("is_valid_indian_plate") else "No",
            "state_code": r.get("state_code", ""),
            "source": r.get("source", ""),
            "status": r.get("status", ""),
            "detection_method": r.get("detection_method", ""),
            "created_at": r.get("created_at", ""),
        })
    df = pd.DataFrame(rows, columns=COLUMN_ORDER)
    return df


def export_to_csv(records: list) -> str:
    os.makedirs(Config.EXPORT_FOLDER, exist_ok=True)
    df = _prepare_dataframe(records)
    filename = f"detections_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    filepath = os.path.join(Config.EXPORT_FOLDER, filename)
    df.to_csv(filepath, index=False)
    return filepath


def export_to_excel(records: list) -> str:
    os.makedirs(Config.EXPORT_FOLDER, exist_ok=True)
    df = _prepare_dataframe(records)
    filename = f"detections_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    filepath = os.path.join(Config.EXPORT_FOLDER, filename)

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Detections")
        worksheet = writer.sheets["Detections"]
        # Auto-fit column widths roughly based on content length
        for i, col in enumerate(df.columns, start=1):
            max_len = max([len(str(col))] + [len(str(v)) for v in df[col].tolist()]) if len(df) else len(col)
            worksheet.column_dimensions[worksheet.cell(row=1, column=i).column_letter].width = max_len + 4

    return filepath
