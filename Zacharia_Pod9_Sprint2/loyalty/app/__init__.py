"""Flask application factory for the Loyalty & Coupon service."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from flask import Flask, jsonify

from app.config import CONFIG_BY_NAME, ProductionConfig
from app.errors import register_error_handlers
from app.extensions import cors, db, migrate


def create_app(
    config_name: str | None = None,
    config_overrides: dict | None = None,
) -> Flask:
    """Create and configure a Flask application instance."""
    load_dotenv()

    env_name = (config_name or os.getenv("FLASK_ENV", "development")).lower()
    config_cls = CONFIG_BY_NAME.get(env_name, CONFIG_BY_NAME["development"])
    if config_cls is ProductionConfig and not config_overrides:
        ProductionConfig.validate()

    app = Flask(__name__)
    app.config.from_object(config_cls)
    if config_overrides:
        app.config.update(config_overrides)

    db.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=False,
    )

    # Import SQLAlchemy models so Alembic / Flask-Migrate detects metadata.
    from app import models  # noqa: F401
    from app.api.campaigns import campaigns_bp
    from app.api.coupons import coupons_bp
    from app.api.loyalty import loyalty_bp
    from app.jobs.cli import register_job_commands
    from app.jobs.scheduler import start_scheduler

    register_error_handlers(app)
    app.register_blueprint(loyalty_bp)
    app.register_blueprint(coupons_bp)
    app.register_blueprint(campaigns_bp)
    register_job_commands(app)
    start_scheduler(app)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "loyalty-coupon-api"}), 200

    return app
