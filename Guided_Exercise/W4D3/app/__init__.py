import os
from flask import Flask, jsonify
from flask_cors import CORS
from app.routes import students_bp
from config import DevelopmentConfig, ProductionConfig


def create_app():
    app = Flask(__name__)

    environment = os.getenv("FLASK_ENV", "development")

    if environment == "production":
        app.config.from_object(ProductionConfig)
    else:
        app.config.from_object(DevelopmentConfig)

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": ["http://localhost:5001"]
            }
        }
    )

    app.register_blueprint(students_bp)

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def internal_server_error(error):
        return jsonify({"error": "Internal server error"}), 500

    return app