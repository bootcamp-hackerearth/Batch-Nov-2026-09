"""Application factory for W5D5 (Flask-Migrate + python-dotenv + ORM CRUD)."""

from __future__ import annotations

import os
from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from app.blueprints.authors import authors_bp
from app.blueprints.books import books_bp
from app.blueprints.members import members_bp
from app.config import config_by_name
from app.extensions import db, migrate


def create_app(config_name: str | None = None) -> Flask:
    load_dotenv()

    env_name = (config_name or os.environ.get("FLASK_ENV") or "development").strip().lower()
    config_cls = config_by_name.get(env_name, config_by_name["development"])

    app = Flask(__name__)
    app.config.from_object(config_cls)

    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    # Ensure models are imported so Flask-Migrate detects all tables
    from app import models  # noqa: F401

    app.register_blueprint(authors_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(members_bp)

    @app.get("/hello")
    def hello():
        return jsonify({"status": "ok", "message": "Hello from W5D5 Migrated ORM API!"}), 200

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
