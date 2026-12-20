from flask import Flask, app, jsonify
from flask_cors import CORS

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from werkzeug.exceptions import HTTPException

from loyalty.config import DevelopmentConfig
from loyalty.extensions import db, migrate



def create_app(config_class=DevelopmentConfig):

    # Create Flask application
    app = Flask(__name__)

    # Load configuration settings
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
    from loyalty.api.loyalty import loyalty_bp

    app.register_blueprint(loyalty_bp)
    # Import Member Blueprint
    from loyalty.api.members import members_bp

    # Register Member Blueprint
    app.register_blueprint(members_bp)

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

    # Common HTTP error handler
    @app.errorhandler(HTTPException)
    def handle_http_error(error):

        response = error.get_response()

        response.set_data(
            app.json.dumps({
                "error": {
                    "code": error.name.upper().replace(" ", "_"),
                    "message": error.description
                }
            })
        )

        response.content_type = "application/json"

        return response

    # Common unexpected database error handler
    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error):

        db.session.rollback()

        app.logger.exception(
            "Unexpected database error"
        )

        return jsonify({
            "error": {
                "code": "DATABASE_ERROR",
                "message": "Database operation failed"
            }
        }), 500
    from loyalty.jobs.tiers import recalculate_tiers_command

    app.cli.add_command(recalculate_tiers_command)
    from loyalty.api.coupons import coupons_bp

    app.register_blueprint(coupons_bp)
    from loyalty.jobs.expiry import run_expiry_command

    app.cli.add_command(run_expiry_command)
    from loyalty.api.campaigns import campaigns_bp

    app.register_blueprint(campaigns_bp)
    # Return configured application
    return app