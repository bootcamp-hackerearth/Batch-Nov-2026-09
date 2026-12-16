from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from loyalty.config import DevelopmentConfig
from loyalty.extensions import db, migrate


def create_app(config_class=DevelopmentConfig):

    # Create Flask application
    app = Flask(__name__)

    # Load configuration
    app.config.from_object(config_class)

    # Initialize SQLAlchemy
    db.init_app(app)

    # Register database models
    from loyalty import models

    # Initialize Flask-Migrate
    migrate.init_app(app, db)

    # Configure CORS
    CORS(
        app,
        resources={
            r"/api/.*": {
                "origins": app.config["CORS_ORIGIN"]
            }
        }
    )

    # Application health endpoint
    @app.get("/health")
    def health():

        return jsonify({
            "status": "running",
            "project": "RET-CP-03",
            "sprint": 2
        }), 200

    # Database health endpoint
    @app.get("/health/db")
    def database_health():

        try:
            db.session.execute(text("SELECT 1"))

            return jsonify({
                "database": "connected"
            }), 200

        except SQLAlchemyError:

            db.session.rollback()

            app.logger.exception(
                "Database connection check failed"
            )

            return jsonify({
                "database": "connection failed"
            }), 503

    return app