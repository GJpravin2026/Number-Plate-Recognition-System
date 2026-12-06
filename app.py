"""
app.py
------
Application factory / entry point for the Number Plate Character
Recognition System.

Run with:
    python app.py

Then open http://127.0.0.1:5000 in a browser.
"""

from flask import Flask
from config import Config, ensure_directories
from services.db_service import init_db

from routes.dashboard_routes import dashboard_bp
from routes.upload_routes import upload_bp
from routes.camera_routes import camera_bp
from routes.history_routes import history_bp
from routes.analytics_routes import analytics_bp
from routes.export_routes import export_bp
from routes.settings_routes import settings_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    ensure_directories()
    init_db()

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(camera_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(settings_bp)

    @app.errorhandler(404)
    def not_found(e):
        return "Page not found. <a href='/'>Return to dashboard</a>", 404

    @app.errorhandler(413)
    def too_large(e):
        return "Uploaded file is too large (max 16 MB).", 413

    return app


app = create_app()

if __name__ == "__main__":
    print("=" * 60)
    print(" Number Plate Character Recognition System")
    print(" Starting Flask development server...")
    print(" Open http://127.0.0.1:5000 in your browser")
    print("=" * 60)
    app.run(debug=True, host="0.0.0.0", port=5000)
