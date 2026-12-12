from loyalty.config import (
    POINT_VALUE_INR,
    MIN_REDEEM_POINTS
)

from loyalty.utils.decorators import log_execution

from loyalty.exceptions import (
    InvalidPointsError,
    InsufficientPointsError
)


@log_execution
def redeem_fifo(entries, points, today):

    if type(points) is not int:
        raise InvalidPointsError(
            "Points must be an integer"
        )

    if points < MIN_REDEEM_POINTS:
        raise InvalidPointsError(
            "Minimum 200 points required"
        )

    if points % 50 != 0:
        raise InvalidPointsError(
            "Points must be in multiples of 50"
        )

    eligible = [
        entry for entry in entries
        if entry["expires_at"] >= today
        and entry["available_points"] > 0
    ]

    eligible = sorted(
        eligible,
        key=lambda entry: entry["created_at"]
    )

    available = sum(
        entry["available_points"]
        for entry in eligible
    )

    if points > available:
        raise InsufficientPointsError(
            "Insufficient points"
        )

    remaining = points
    consumed = []

    for entry in eligible:

        if remaining == 0:
            break

        take = min(
            entry["available_points"],
            remaining
        )

        consumed.append({
            "entry_id": entry["entry_id"],
            "points": take
        })

        remaining -= take

    return {
        "redeemed_points": points,
        "discount": points * POINT_VALUE_INR,
        "balance": available - points,
        "consumed": consumed
    }