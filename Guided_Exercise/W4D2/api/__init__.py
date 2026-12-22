from flask import Flask
def create_app(config_object: str = 'config.DevelopmentConfig'):
    app = Flask(__name__)
    # Register blueprints
    from api.routes.students import students_bp
    app.config.from_object(config_object)
    app.register_blueprint(students_bp, url_prefix="/api/students")

    return app