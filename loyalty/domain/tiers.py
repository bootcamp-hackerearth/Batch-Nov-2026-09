
from decimal import Decimal, InvalidOperation


DEFAULT_TIER = "Silver"


def calculate_tier(qualifying_amount, tier_rules=None):
    """
    Calculate a member's tier.

    Silver is the default tier.

    Args:
        qualifying_amount: Member's qualifying amount.
        tier_rules: List of (minimum_amount, tier_name) tuples.

    Returns:
        Member's tier name.
    """

    # Step 1: Validate qualifying amount
    try:
        qualifying_amount = Decimal(str(qualifying_amount))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid qualifying amount")

    if not qualifying_amount.is_finite():
        raise ValueError("Qualifying amount must be finite")

    if qualifying_amount < 0:
        raise ValueError("Qualifying amount cannot be negative")

    # Step 2: Assign default tier
    current_tier = DEFAULT_TIER

    # Step 3: Get tier upgrade rules
    tier_rules = tier_rules or []

    # Step 4: Sort thresholds from lowest to highest
    tier_rules = sorted(
        tier_rules,
        key=lambda rule: Decimal(str(rule[0]))
    )

    # Step 5: Check which tier the member qualifies for
    for minimum_amount, tier_name in tier_rules:

        if qualifying_amount >= Decimal(str(minimum_amount)):
            current_tier = tier_name

    # Step 6: Return final tier
    return current_tier
