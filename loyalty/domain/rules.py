
from datetime import timedelta
from decimal import Decimal, InvalidOperation, ROUND_FLOOR


def calculate_earn_points(net_amount):
    """R-01: Earn 1 point per INR 100, rounded down."""
    try:
        amount = Decimal(str(net_amount))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid net amount")

    if not amount.is_finite() or amount < 0:
        raise ValueError("Net amount must be non-negative")

    return int(
        (amount / Decimal("100")).to_integral_value(
            rounding=ROUND_FLOOR
        )
    )


def validate_redemption_points(points):
    """R-02: Minimum 200 points, in multiples of 50."""
    if (
        not isinstance(points, int)
        or isinstance(points, bool)
        or points < 200
        or points % 50 != 0
    ):
        raise ValueError(
            "Redemption must be at least 200 points "
            "and in multiples of 50"
        )

    return True


def calculate_redemption_value(points):
    """R-02: 1 point = INR 0.25."""
    validate_redemption_points(points)

    return Decimal(points) * Decimal("0.25")


def calculate_points_expiry(created_at):
    """R-03: Points expire 365 days after earning."""
    return created_at + timedelta(days=365)
