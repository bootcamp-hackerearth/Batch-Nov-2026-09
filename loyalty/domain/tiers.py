"""F-03 / R-04 Tiers - based on points EARNED in the last 12 months."""
from calendar import monthrange
from datetime import datetime

from config import DEFAULT_TIER, GOLD_THRESHOLD, PLATINUM_THRESHOLD
from domain.errors import InvalidInputError
from domain.utils import to_decimal

TIER_RULES = [(GOLD_THRESHOLD, "Gold"), (PLATINUM_THRESHOLD, "Platinum")]


def calculate_tier(qualifying_amount, tier_rules=None):
    """Silver by default, Gold >= 5,000, Platinum >= 20,000 points."""
    points = to_decimal(qualifying_amount, "qualifying amount")
    if points < 0:
        raise InvalidInputError("qualifying amount cannot be negative")

    tier = DEFAULT_TIER
    rules = TIER_RULES if tier_rules is None else tier_rules
    for minimum, name in sorted(rules, key=lambda rule: to_decimal(rule[0])):
        if points >= to_decimal(minimum):
            tier = name
    return tier


def subtract_12_months(current_date):
    """Date exactly 12 calendar months earlier (29 Feb -> 28 Feb)."""
    year = current_date.year - 1
    day = min(current_date.day, monthrange(year, current_date.month)[1])
    return current_date.replace(year=year, day=day)


def get_qualifying_points(ledger, member_id, now=None):
    """Points earned by the member in the last 12 months (redemptions do not reduce it)."""
    now = now or datetime.now()
    cutoff = subtract_12_months(now)
    return sum(
        e.points for e in ledger
        if e.member_id == member_id
        and e.entry_type == "earn"
        and e.points > 0
        and cutoff <= e.created_at <= now
    )


def calculate_member_tier(member, ledger, now=None):
    """`member` may be a LoyaltyMember or just a member_id."""
    member_id = getattr(member, "member_id", member)
    return calculate_tier(get_qualifying_points(ledger, member_id, now))