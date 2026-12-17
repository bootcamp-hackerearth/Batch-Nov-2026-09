
import os
from dotenv import load_dotenv

# Load environment variables from the .env file.
load_dotenv()


class Config:
    # Application security configuration.
    SECRET_KEY = os.getenv("SECRET_KEY", "development-secret")

    # Database connection settings.
    SQLALCHEMY_DATABASE_URI = os.getenv("REPORT_DATABASE_URL")

    # Disable unnecessary SQLAlchemy modification tracking.
    SQLALCHEMY_TRACK_MODIFICATIONS = False
