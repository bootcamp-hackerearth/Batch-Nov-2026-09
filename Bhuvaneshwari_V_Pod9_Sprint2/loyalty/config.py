import os

from decimal import Decimal
from pathlib import Path
from dotenv import load_dotenv


# Find the root directory of the Sprint 2 project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from the project's .env file
load_dotenv(BASE_DIR / ".env", override=True)


# Common application configuration
class Config:

    SECRET_KEY = os.getenv("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    CORS_ORIGIN = os.getenv(
        "CORS_ORIGIN",
        "http://localhost:5001"
    )

    # Loyalty business rules
    POINTS_PER_100_INR = 1

    POINT_VALUE_INR = Decimal("0.25")

    MIN_REDEEM_POINTS = 200

    REDEEM_MULTIPLE = 50

    EXPIRY_DAYS = 365

    GOLD_THRESHOLD = 5000

    PLATINUM_THRESHOLD = 20000

    ALERT_THRESHOLD_PCT = 80


# Configuration for local development
class DevelopmentConfig(Config):

    DEBUG = True


# Configuration for automated testing
class TestingConfig(Config):

    TESTING = True

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL"
    )


# Configuration for production
class ProductionConfig(Config):

    DEBUG = False