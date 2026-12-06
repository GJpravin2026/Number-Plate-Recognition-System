"""
analytics_routes.py
---------------------
Analytics page: charts for state-wise distribution, confidence buckets,
and monthly success/failure trend.
"""

from flask import Blueprint, render_template, jsonify
from services import db_service

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.route("/analytics")
def analytics_page():
    data = db_service.get_analytics_data()
    stats = db_service.get_dashboard_stats()
    return render_template("analytics.html", data=data, stats=stats, active_page="analytics")


@analytics_bp.route("/api/analytics")
def analytics_api():
    return jsonify(db_service.get_analytics_data())
