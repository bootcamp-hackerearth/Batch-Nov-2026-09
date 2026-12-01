import os
from dotenv import load_dotenv
load_dotenv()

DATABASE_URL:str=os.getenv("DATABASE_URL","")
POINTS_PER_100_INR:int=os.getenv("POINTS_PER_100_INR","10")
POINT_VALUE_INR: float = float(os.getenv("POINT_VALUE_INR", "0.25"))
MIN_REDEEM_POINTS: int = int(os.getenv("MIN_REDEEM_POINTS", "100"))
EXPIRY_DAYS: int = int(os.getenv("EXPIRY_DAYS", "365"))
GOLD_THRESHOLD: int = int(os.getenv("GOLD_THRESHOLD", "5000"))
PLATINUM_THRESHOLD: int = int(os.getenv("PLATINUM_THRESHOLD", "15000"))
ALERT_THRESHOLD_PCT: float = float(os.getenv("ALERT_THRESHOLD_PCT", "80.0"))