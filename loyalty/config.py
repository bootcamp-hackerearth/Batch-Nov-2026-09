import os
from dotenv import load_dotenv
from decimal import Decimal

# Load environment variables from .env
load_dotenv()

# Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://localhost/loyalty"
)

# Points configuration
POINTS_PER_100_INR = int(
    os.getenv("POINTS_PER_100_INR", 1)
)

POINT_VALUE_INR = Decimal(
    os.getenv("POINT_VALUE_INR", "0.25")
)

MIN_REDEEM_POINTS = int(
    os.getenv("MIN_REDEEM_POINTS", 200)
)

# Points expiry
EXPIRY_DAYS = int(
    os.getenv("EXPIRY_DAYS", 365)
)

# Customer tier thresholds
GOLD_THRESHOLD = int(
    os.getenv("GOLD_THRESHOLD", 5000)
)

PLATINUM_THRESHOLD = int(
    os.getenv("PLATINUM_THRESHOLD", 20000)
)

# Liability alert configuration
ALERT_THRESHOLD_PCT = int(
    os.getenv("ALERT_THRESHOLD_PCT", 80)
)

REDEEM_MULTIPLE = 50                    # R-02              
DEFAULT_TIER = "Silver"                 # F-03
PERCENT_OFF_MIN = 1                     # F-04
PERCENT_OFF_MAX = 50                    # F-04