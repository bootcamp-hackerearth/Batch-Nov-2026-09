"""Application factory for W4D2."""

from __future__ import annotations

import os
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from app.blueprints.students import students_bp
from app.config import config_by_name


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure a Flask application instance."""
    env_name = (config_name or os.environ.get("FLASK_ENV") or "development").strip().lower()
    config_cls = config_by_name.get(env_name, config_by_name["development"])

    app = Flask(__name__)
    app.config.from_object(config_cls)

    app.extensions["students_store"] = {
        "next_id": 3,
        "items": {
            1: {"id": 1, "name": "Alice", "email": "alice@example.com", "cohort": "Nov-2026"},
            2: {"id": 2, "name": "Bob", "email": "bob@example.com", "cohort": "Nov-2026"},
        },
    }

    app.register_blueprint(students_bp)

    @app.get("/")
    @app.get("/hello")
    def hello():
        return jsonify({
            "status": "ok",
            "app_name": app.config.get("APP_NAME"),
            "env": app.config.get("ENV_NAME", env_name),
            "message": "Hello from W4D2 App Factory!",
        }), 200

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        return jsonify({
            "status": "error",
            "code": exc.code or 500,
            "message": exc.description or "HTTP error",
        }), exc.code or 500

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception):
        return jsonify({
            "status": "error",
            "code": 500,
            "message": "Internal server error.",
        }), 500

    return app
