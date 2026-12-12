from loyalty.config import POINTS_PER_100_INR
from loyalty.utils.decorators import log_execution
from loyalty.exceptions import InvalidAmountError
@log_execution
def earn_points(grand_total, tax):
    if tax < 0 or grand_total < tax:
        raise InvalidAmountError("Invalid amount")

    net_amount = grand_total - tax
    points = int(net_amount // 100) * POINTS_PER_100_INR

    return points
def create_points_calculator(
    points_per_100: int = POINTS_PER_100_INR
):

    if type(points_per_100) is not int:
        raise ValueError("Earning rate must be an integer")

    if points_per_100 <= 0:
        raise ValueError("Earning rate must be positive")

    def calculate(net_amount: float) -> int:

        if net_amount < 0:
            raise InvalidAmountError("Net amount cannot be negative")

        return int(net_amount // 100) * points_per_100

    return calculate