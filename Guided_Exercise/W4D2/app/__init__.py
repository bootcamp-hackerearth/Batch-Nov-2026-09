import os
from flask import Flask
from app.routes import students_bp
from config import DevelopmentConfig, ProductionConfig


def create_app():
    app = Flask(__name__)

    environment = os.getenv("FLASK_ENV", "development")

    if environment == "production":
        app.config.from_object(ProductionConfig)
    else:
        app.config.from_object(DevelopmentConfig)

    app.register_blueprint(students_bp)

    return app