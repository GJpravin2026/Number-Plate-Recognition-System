"""
dashboard_routes.py
--------------------
Home/dashboard page: summary cards, recent detections table, mini charts.
"""

from flask import Blueprint, render_template, jsonify
from services import db_service

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def dashboard():
    stats = db_service.get_dashboard_stats()
    return render_template("dashboard.html", stats=stats, active_page="dashboard")


@dashboard_bp.route("/api/dashboard/stats")
def dashboard_stats_api():
    """JSON endpoint used to refresh the dashboard cards/charts without a full page reload."""
    return jsonify(db_service.get_dashboard_stats())
