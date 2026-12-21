"""Application factory for W4D3 with CORS and JSON error handlers."""

from __future__ import annotations

import os
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from app.blueprints.students import students_bp
from app.config import config_by_name


def create_app(config_name: str | None = None) -> Flask:
    env_name = (config_name or os.environ.get("FLASK_ENV") or "development").strip().lower()
    config_cls = config_by_name.get(env_name, config_by_name["development"])

    app = Flask(__name__)
    app.config.from_object(config_cls)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    app.extensions["students_list"] = [
        {"id": 1, "name": "Alice", "email": "alice@example.com", "age": 22, "cohort": "Nov-2026"},
        {"id": 2, "name": "Bob", "email": "bob@example.com", "age": 24, "cohort": "Nov-2026"},
    ]
    app.extensions["next_student_id"] = 3

    app.register_blueprint(students_bp)

    @app.get("/hello")
    def hello():
        return jsonify({"status": "ok", "message": "Hello from W4D3 CRUD + CORS API!"}), 200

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
