from flask import Flask, jsonify
from config import DevelopmentConfig
from loyalty.extensions import db, migrate, cors

def create_app(config_class=DevelopmentConfig):
    from loyalty import models
    
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    
    cors.init_app(
        app,
        resources={
            r"/api/*": {
                "origins": app.config["CORS_ORIGIN"]
            }
        }
    )

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            "error": "Bad request"
        }), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "error": "Resource not found"
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            "error": "Method not allowed"
        }), 405

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()

        return jsonify({
            "error": "Internal server error"
        }), 500

    return app
