import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY =os.getenv("SECRET_KEY")
    CORS_ORIGIN=os.getenv("CORS_ORIGIN_URL","http://localhost:3000")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    POINTS_PER_100_INR=1 
    POINT_VALUE_INR = 0.25 
    MIN_REDEEM_POINTS = 200 
    EXPIRY_DAYS = 365 
    GOLD_THRESHOLD = 5000 
    PLATINUM_THRESHOLD = 20000 
    ALERT_THRESHOLD_PCT = 80

class DevelopmentConfig(Config):
    DEBUG = True

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.getenv("TESTING_DB_URL")
