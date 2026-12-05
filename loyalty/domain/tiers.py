
from datetime import datetime
from calendar import monthrange
from decimal import Decimal, InvalidOperation

DEFAULT_TIER = "Silver"

TIER_RULES = [
    (5000, "Gold"),
    (20000, "Platinum")
]


def calculate_tier(qualifying_amount, tier_rules=None):
    """Calculate a member's tier based on qualifying points."""

    try:
        qualifying_amount = Decimal(str(qualifying_amount))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid qualifying amount")

    if not qualifying_amount.is_finite():
        raise ValueError("Qualifying amount must be finite")

    if qualifying_amount < 0:
        raise ValueError("Qualifying amount cannot be negative")

    current_tier = DEFAULT_TIER
    tier_rules = TIER_RULES if tier_rules is None else tier_rules

    tier_rules = sorted(
        tier_rules,
        key=lambda rule: Decimal(str(rule[0]))
    )

    for minimum_points, tier_name in tier_rules:
        if qualifying_amount >= Decimal(str(minimum_points)):
            current_tier = tier_name

    return current_tier


def subtract_12_months(current_date):
    """Return the date exactly 12 calendar months before current_date."""

    year = current_date.year
    month = current_date.month - 12

    while month <= 0:
        month += 12
        year -= 1

    day = min(
        current_date.day,
        monthrange(year, month)[1]
    )

    return current_date.replace(
        year=year,
        month=month,
        day=day
    )


def calculate_member_tier(member, ledger, now=None):
    """
    R-04: Calculate tier using points earned in the last 12 months.
    """

    now = now or datetime.now()
    cutoff_date = subtract_12_months(now)

    qualifying_points = sum(
        entry.points
        for entry in ledger
        if entry.member_id == member.member_id
        and entry.entry_type == "earn"
        and entry.points > 0
        and cutoff_date <= entry.created_at <= now
    )

    return calculate_tier(qualifying_points)
