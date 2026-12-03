
from decimal import Decimal, InvalidOperation


def calculate_earn_points(grand_total, tax):
    """
    Calculate loyalty points earned from a transaction.

    Formula:
        net_amount = grand_total - tax
        points = floor(net_amount / 100)

    Args:
        grand_total: Total amount after discounts and coupons.
        tax: Tax included in the grand total.

    Returns:
        Integer number of points earned.
    """

    # Step 1: Validate inputs
    try:
        grand_total = Decimal(str(grand_total))
        tax = Decimal(str(tax))
    except (InvalidOperation, ValueError):
        raise ValueError("Grand total and tax must be valid numbers")

    if not grand_total.is_finite() or not tax.is_finite():
        raise ValueError("Amounts must be finite numbers")

    if grand_total < 0 or tax < 0:
        raise ValueError("Amounts cannot be negative")

    # Step 2: Calculate net amount
    net_amount = grand_total - tax

    # Step 3: Validate net amount
    if net_amount < 0:
        raise ValueError("Tax cannot exceed grand total")

    # Step 4: Calculate points
    points = int(net_amount // Decimal("100"))

    # Step 5: Return earned points
    return points
