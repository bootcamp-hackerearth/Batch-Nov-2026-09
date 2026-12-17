
from flask import Flask
from config import Config
from extensions import db
from loyalty.api.member import member_bp


# Application factory
def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)
    db.init_app(app)

    # Register member API routes
    app.register_blueprint(member_bp)

    # Home route to check application status
    @app.route("/")
    def home():
        return {"message": "Loyalty application is running"}

    return app


# Create the Flask application
app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
