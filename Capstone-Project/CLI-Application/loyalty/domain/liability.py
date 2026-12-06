from loyalty.config import POINT_VALUE_INR


def calculate_liability(
    unredeemed_points,
    unredeemed_coupon_value,
    budget_inr
):
    if unredeemed_points < 0:
        raise ValueError("Points cannot be negative")

    if unredeemed_coupon_value < 0:
        raise ValueError("Coupon value cannot be negative")

    if budget_inr <= 0:
        raise ValueError("Budget must be greater than zero")

    points_value = unredeemed_points * POINT_VALUE_INR

    liability = points_value + unredeemed_coupon_value

    percent_used = (liability / budget_inr) * 100

    return {
        "points_value": points_value,
        "coupon_value": unredeemed_coupon_value,
        "liability_inr": liability,
        "budget_inr": budget_inr,
        "percent_used": round(percent_used, 2),
        "remaining_budget": budget_inr - liability
    }
from loyalty.config import ALERT_THRESHOLD_PCT


def check_budget_alert(liability, budget):
    if liability < 0:
        raise ValueError("Liability cannot be negative")

    if budget <= 0:
        raise ValueError("Budget must be greater than zero")

    percentage = (liability / budget) * 100

    return percentage >= ALERT_THRESHOLD_PCT