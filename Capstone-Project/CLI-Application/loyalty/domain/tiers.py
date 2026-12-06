def default_tier():
    return "Silver"
from loyalty.config import GOLD_THRESHOLD, PLATINUM_THRESHOLD


def calculate_tier(earned_points):
    if earned_points < 0:
        raise ValueError("Points cannot be negative")

    if earned_points >= PLATINUM_THRESHOLD:
        return "Platinum"

    elif earned_points >= GOLD_THRESHOLD:
        return "Gold"

    else:
        return default_tier()