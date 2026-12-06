"""
export_routes.py
------------------
Export page + endpoints for downloading detection history as CSV or Excel.
"""

from flask import Blueprint, render_template, send_file, request, jsonify
from services import db_service, export_service

export_bp = Blueprint("export", __name__)


@export_bp.route("/export")
def export_page():
    stats = db_service.get_dashboard_stats()
    return render_template("export.html", stats=stats, active_page="export")


@export_bp.route("/api/export/csv")
def export_csv_api():
    records = db_service.get_all_detections(limit=100000)
    if not records:
        return jsonify({"success": False, "error": "No records to export."}), 400
    filepath = export_service.export_to_csv(records)
    return send_file(filepath, as_attachment=True, download_name="detections_export.csv")


@export_bp.route("/api/export/excel")
def export_excel_api():
    records = db_service.get_all_detections(limit=100000)
    if not records:
        return jsonify({"success": False, "error": "No records to export."}), 400
    filepath = export_service.export_to_excel(records)
    return send_file(filepath, as_attachment=True, download_name="detections_export.xlsx")
