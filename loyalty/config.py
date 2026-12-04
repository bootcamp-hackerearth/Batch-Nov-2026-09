
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://localhost/loyalty"
)

# Loyalty points configuration
POINTS_PER_100_INR = int(
    os.getenv("POINTS_PER_100_INR", "1")
)

POINT_VALUE_INR = float(
    os.getenv("POINT_VALUE_INR", "0.25")
)

MIN_REDEEM_POINTS = int(
    os.getenv("MIN_REDEEM_POINTS", "200")
)

EXPIRY_DAYS = int(
    os.getenv("EXPIRY_DAYS", "365")
)

# Membership tier configuration
GOLD_THRESHOLD = int(
    os.getenv("GOLD_THRESHOLD", "5000")
)

PLATINUM_THRESHOLD = int(
    os.getenv("PLATINUM_THRESHOLD", "20000")
)

# Campaign budget alert configuration
ALERT_THRESHOLD_PCT = int(
    os.getenv("ALERT_THRESHOLD_PCT", "80")
)
