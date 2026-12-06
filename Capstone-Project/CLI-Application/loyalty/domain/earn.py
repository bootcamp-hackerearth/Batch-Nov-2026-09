from loyalty.config import POINTS_PER_100_INR


def earn_points(grand_total, tax):
    if tax < 0 or grand_total < tax:
        raise ValueError("Invalid amount")

    net_amount = grand_total - tax
    points = int(net_amount // 100) * POINTS_PER_100_INR

    return points