
from datetime import date, timedelta
from decimal import Decimal, ROUND_FLOOR


# Calculates points earned from the net transaction amount.
def calculate_points(net_amount_inr):
    amount = Decimal(str(net_amount_inr))

    points = (amount / Decimal("100")).to_integral_value(
        rounding=ROUND_FLOOR
    )

    return int(points)


# Calculates the expiry date as 365 days after earning.
def calculate_expiry_date():
    return date.today() + timedelta(days=365)
