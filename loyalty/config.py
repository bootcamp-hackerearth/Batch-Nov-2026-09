

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://localhost/loyalty")
POINTS_PER_100_INR: int = int(os.getenv("POINTS_PER_100_INR", "1"))
POINT_VALUE_INR: float = float(os.getenv("POINT_VALUE_INR", "0.25"))
MIN_REDEEM_POINTS: int = int(os.getenv("MIN_REDEEM_POINTS", "200"))
EXPIRY_DAYS: int = int(os.getenv("EXPIRY_DAYS", "365"))
GOLD_THRESHOLD: int = int(os.getenv("GOLD_THRESHOLD", "5000"))
PLATINUM_THRESHOLD: int = int(os.getenv("PLATINUM_THRESHOLD", "20000"))
ALERT_THRESHOLD_PCT: int = int(os.getenv("ALERT_THRESHOLD_PCT", "80"))
