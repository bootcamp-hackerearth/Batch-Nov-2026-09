
"""Central configuration for RET-CP-03."""

import os
from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://localhost/loyalty"
)


POINTS_PER_100_INR = 1
POINT_VALUE_INR = 0.25
MIN_REDEEM_POINTS = 200
EXPIRY_DAYS = 365

GOLD_THRESHOLD = 5000
PLATINUM_THRESHOLD = 20000

ALERT_THRESHOLD_PCT = 80
