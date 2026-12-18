# This domain folder defines the bussiness rules for the modules.




from datetime import date, timedelta
from decimal import Decimal


# Maximum value supported by a signed MySQL INTEGER
MAX_LEDGER_POINTS = 2147483647


def calculate_earned_points(net_amount_inr):
    """
    Calculate loyalty points according to F-01 and R-01.

    Every 100 INR earns one point.
    Fractional points are rounded down.
    """

    # Reject invalid data types
    if isinstance(net_amount_inr, bool) or not isinstance( #The value must not be a boolean 
        net_amount_inr, (int, float, Decimal)
    ):
        raise ValueError("Net amount must be a number")

    # Convert the amount into Decimal
    amount = Decimal(str(net_amount_inr))

    # Reject NaN and infinite values
    if not amount.is_finite():
        raise ValueError("Net amount must be finite")

    # Reject negative purchase amounts
    if amount < 0:
        raise ValueError("Net amount cannot be negative")

    # Prevent overflow of the database integer column
    if amount >= Decimal(MAX_LEDGER_POINTS + 1) * 100:
        raise ValueError("Net amount exceeds supported limit")

    # Calculate whole points
    points_earned = int(amount) // 100

    return points_earned


def calculate_expiry_date(earned_on: date, expiry_days: int = 365):
    """
    Calculate points expiry date according to R-03.
    """

    return earned_on + timedelta(days=expiry_days)