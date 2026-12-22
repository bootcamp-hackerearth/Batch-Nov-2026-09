import os
from flask import Flask
from app.config import config_by_name
from app.extensions import db, migrate
from app.errors import register_error_handlers


def create_app(config_name=None):
    config_name = config_name or os.environ.get("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL is not set. Check your .env file.")

    db.init_app(app)
    migrate.init_app(app, db)

    from app import models  # noqa: F401
    from app.blueprints.loyalty import loyalty_bp
    app.register_blueprint(loyalty_bp)

    from app.blueprints.coupons import coupons_bp
    app.register_blueprint(coupons_bp)

    from app.blueprints.campaigns import campaigns_bp
    app.register_blueprint(campaigns_bp)

    from app.blueprints.members import members_bp
    app.register_blueprint(members_bp)

    from app.blueprints.maintenance import maintenance_bp
    app.register_blueprint(maintenance_bp)

    register_error_handlers(app)      # <- the missing line

    return app