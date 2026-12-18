from datetime import datetime


GOLD_THRESHOLD = 5000

PLATINUM_THRESHOLD = 20000


def calculate_tier(total_earned):

    """
    Determine membership tier based on
    points earned during the last 12 months.
    """

    if type(total_earned) is not int:

        raise ValueError(
            "Total earned points must be an integer"
        )

    if total_earned < 0:

        raise ValueError(
            "Total earned points cannot be negative"
        )

    if total_earned >= PLATINUM_THRESHOLD:

        return "Platinum"

    elif total_earned >= GOLD_THRESHOLD:

        return "Gold"

    else:

        return "Silver"


def tier_window_start(as_of: datetime):

    """
    Calculate the starting time of the
    previous 12 calendar months.
    """

    try:

        return as_of.replace(
            year=as_of.year - 1
        )

    except ValueError:

        # Handle February 29 in leap years
        return as_of.replace(
            year=as_of.year - 1,
            day=28
        )