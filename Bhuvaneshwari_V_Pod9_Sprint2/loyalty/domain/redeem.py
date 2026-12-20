from decimal import Decimal


MIN_REDEEM_POINTS = 200

REDEEM_MULTIPLE = 50

POINT_VALUE_INR = Decimal("0.25")

MAX_LEDGER_POINTS = 2147483647


def validate_redemption_points(points):

    """
    Validate the number of points requested
    for redemption.
    """

    # Reject non-integer values
    if type(points) is not int:

        raise ValueError(
            "Redemption points must be an integer"
        )

    # Validate minimum redemption
    if points < MIN_REDEEM_POINTS:

        raise ValueError(
            "Minimum redemption is 200 points"
        )

    # Validate redemption increments
    if points % REDEEM_MULTIPLE != 0:

        raise ValueError(
            "Redemption points must be a multiple of 50"
        )

    # Protect the database integer column
    if points > MAX_LEDGER_POINTS:

        raise ValueError(
            "Redemption points exceed supported limit"
        )

    return points


def calculate_redemption_value(points):

    """
    Convert loyalty points into INR.
    """

    validate_redemption_points(points)

    return Decimal(points) * POINT_VALUE_INR