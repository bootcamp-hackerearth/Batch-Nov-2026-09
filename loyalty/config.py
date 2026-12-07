
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://localhost/loyalty"
)

# Loyalty points configuration
POINTS_PER_100_INR = 1
POINT_VALUE_INR = 0.25
MIN_REDEEM_POINTS = 200
EXPIRY_DAYS = 365

# Membership tier configuration
GOLD_THRESHOLD = 5000
PLATINUM_THRESHOLD = 20000

# Campaign budget alert configuration
ALERT_THRESHOLD_PCT = 80
