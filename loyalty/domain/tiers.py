from datetime import date, datetime
from typing import Iterable

from loyalty import config


def calculate_member_tier(
    earn_entries: Iterable[dict],
    today: date
) -> str:
    """
    Calculate a member's tier using points earned
    during the last 12 months.
    """

    if not isinstance(today, date):
        raise TypeError("today must be a date")

    # Find the date 12 months before today
    try:
        start_date = today.replace(year=today.year - 1)
    except ValueError:
        # Handles February 29 in a leap year
        start_date = today.replace(
            year=today.year - 1,
            day=28
        )

    total_points = 0

    for entry in earn_entries:

        # Process only earning entries
        if entry.get("entry_type") != "earn":
            continue

        if "created_at" not in entry or "points" not in entry:
            raise ValueError(
                "Earn entries must contain created_at and points"
            )

        earned_date = entry["created_at"]

        # Convert datetime to date when necessary
        if isinstance(earned_date, datetime):
            earned_date = earned_date.date()

        if not isinstance(earned_date, date):
            raise TypeError("created_at must be a date or datetime")

        points = entry["points"]

        if (
            not isinstance(points, int)
            or isinstance(points, bool)
            or points < 0
        ):
            raise ValueError("Earned points must be a non-negative integer")

        # Include entries within the last 12 months
        if start_date <= earned_date <= today:
            total_points += points

    # Assign the member's tier
    if total_points >= config.PLATINUM_THRESHOLD:
        return "Platinum"

    elif total_points >= config.GOLD_THRESHOLD:
        return "Gold"

    return "Silver"