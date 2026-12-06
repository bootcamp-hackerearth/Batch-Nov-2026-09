"""
R-02 / R-03 redemption value rules.

`calculate_earn_points` and `calculate_points_expiry` are re-exported so old
imports keep working - there is still only ONE implementation of each rule.
"""
from decimal import Decimal

from config import MIN_REDEEM_POINTS, POINT_VALUE_INR, REDEEM_MULTIPLE
from domain.earn import calculate_earn_points  # noqa: F401  (single F-01 implementation)
from domain.errors import InvalidInputError
from domain.ledger import calculate_expiry_date

calculate_points_expiry = calculate_expiry_date


def validate_redemption_points(points):
    """R-02: minimum 200 points, in multiples of 50 (422 otherwise)."""
    if not isinstance(points, int) or isinstance(points, bool):
        raise InvalidInputError("points must be a whole number")
    if points < MIN_REDEEM_POINTS:
        raise InvalidInputError(f"minimum redemption is {MIN_REDEEM_POINTS} points")
    if points % REDEEM_MULTIPLE != 0:
        raise InvalidInputError(f"points must be in multiples of {REDEEM_MULTIPLE}")
    return True


def calculate_redemption_value(points):
    """R-02: 1 point = 0.25 INR."""
    validate_redemption_points(points)
    return (Decimal(points) * POINT_VALUE_INR).quantize(Decimal("0.01"))