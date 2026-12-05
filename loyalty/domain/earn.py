
from decimal import Decimal


def calculate_earn_points(grand_total, tax):
    

    grand_total = Decimal(str(grand_total))
    tax = Decimal(str(tax))

    net_amount = grand_total - tax

    points = int(net_amount // Decimal("100"))

    return points
