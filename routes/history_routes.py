"""
history_routes.py
------------------
Recognition history page: searchable/filterable table view, plus
delete (single + bulk) API endpoints.
"""

from flask import Blueprint, render_template, request, jsonify
from services import db_service

history_bp = Blueprint("history", __name__)


@history_bp.route("/history")
def history_page():
    search = request.args.get("search", "").strip()
    status_filter = request.args.get("status", "").strip()
    source_filter = request.args.get("source", "").strip()

    records = db_service.get_all_detections(
        search=search, status_filter=status_filter, source_filter=source_filter
    )
    return render_template(
        "history.html",
        records=records,
        search=search,
        status_filter=status_filter,
        source_filter=source_filter,
        active_page="history",
    )


@history_bp.route("/api/history")
def history_api():
    search = request.args.get("search", "").strip()
    status_filter = request.args.get("status", "").strip()
    source_filter = request.args.get("source", "").strip()
    records = db_service.get_all_detections(
        search=search, status_filter=status_filter, source_filter=source_filter
    )
    return jsonify({"records": records, "count": len(records)})


@history_bp.route("/api/history/<int:detection_id>", methods=["DELETE"])
def delete_detection_api(detection_id):
    deleted = db_service.delete_detection(detection_id)
    if not deleted:
        return jsonify({"success": False, "error": "Record not found."}), 404
    return jsonify({"success": True})


@history_bp.route("/api/history/clear", methods=["DELETE"])
def clear_history_api():
    db_service.delete_all_detections()
    return jsonify({"success": True})
