
from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text
from werkzeug.exceptions import HTTPException

from reporting.config import Config
from reporting.extensions import db


def create_app(test_config=None):
    # Create the Flask application.
    app = Flask(__name__)

    # Load the default application configuration.
    app.config.from_object(Config)

    # Allow tests to provide a separate configuration.
    if test_config:
        app.config.update(test_config)

    # Ensure a database URL is configured.
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("REPORT_DATABASE_URL is not configured")

    # Initialize the database extension.
    db.init_app(app)

    # Allow requests only from the approved frontend origin.
    CORS(app, resources={
        r"/*": {"origins": ["http://localhost:5001"]}
    })

    # Register the reporting API blueprint.
    from reporting.api.reports import reports_bp
    app.register_blueprint(reports_bp)

    # Application health endpoint.
    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "running",
            "module": "Loyalty Analytics and Reporting"
        }), 200

    # Database connectivity health endpoint.
    @app.route("/health/db", methods=["GET"])
    def database_health():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({"database": "connected"}), 200
        except Exception:
            db.session.rollback()
            return jsonify({"database": "disconnected"}), 503

    # Return consistent JSON responses for HTTP errors.
    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({
            "error": error.name,
            "message": error.description
        }), error.code

    # Return a consistent JSON response for unexpected errors.
    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unexpected application error")
        return jsonify({
            "error": "Internal Server Error",
            "message": "An unexpected error occurred"
        }), 500

    return app
