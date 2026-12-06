import math
def earn_points(grand_total:int, tax:int=10)->int:
    """
    Calculates loyalty points earned for a given transaction.
    Arguments: grand_total: int, tax:int
    Returns: points: int
    Raises: ValueError if grand_total<tax or if grand_total,tax<0
    """

    if (grand_total<0 or tax<0):
        raise ValueError("Grand total and tax values must not be -ve")
    if (grand_total-tax<0):
        raise ValueError("Tax cannot be greater than grand total")
    net_amount = grand_total - tax
    points = math.floor(net_amount / 100)
    return points


if __name__ == "__main__":
    earned = earn_points(15000, 1000)
    print("Amount spent: 15000\nTax: 1000")
    print("Points earned:", earned)