import os
from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    POINTS_PER_100_INR = int(os.environ.get("POINTS_PER_100_INR", 1))
    POINT_VALUE_INR = float(os.environ.get("POINT_VALUE_INR", 0.25))
    MIN_REDEEM_POINTS = int(os.environ.get("MIN_REDEEM_POINTS", 200))
    EXPIRY_DAYS = int(os.environ.get("EXPIRY_DAYS", 365))
    GOLD_THRESHOLD = int(os.environ.get("GOLD_THRESHOLD", 5000))
    PLATINUM_THRESHOLD = int(os.environ.get("PLATINUM_THRESHOLD", 20000))
    ALERT_THRESHOLD_PCT = int(os.environ.get("ALERT_THRESHOLD_PCT", 80))
    REDEEM_MULTIPLE = int(os.environ.get("REDEEM_MULTIPLE", 50))   # R-02
    TIER_WINDOW_DAYS = int(os.environ.get("TIER_WINDOW_DAYS", 365))   # "last 12 months"
    JOB_TOKEN = os.environ.get("JOB_TOKEN")

    SQLALCHEMY_ENGINE_OPTIONS = {"pool_size": 32, "max_overflow": 16, "pool_pre_ping": True}

class DevelopmentConfig(BaseConfig):
    DEBUG = True

class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL")   # no fallback on purpose

class ProductionConfig(BaseConfig):
    DEBUG = False


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}