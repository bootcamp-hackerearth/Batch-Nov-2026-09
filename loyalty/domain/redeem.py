
from decimal import Decimal

from loyalty import config


def redeem_points_fifo(earn_entries, points_to_redeem, today):
    """
    Redeem loyalty points using the FIFO method.

    The oldest unexpired earned points are consumed first.
    The original earn_entries are not modified.
    """

    # Validate the requested points
    if not isinstance(points_to_redeem, int) or isinstance(points_to_redeem, bool):
        return {
            "success": False,
            "reason": "Points must be an integer"
        }

    if points_to_redeem < config.MIN_REDEEM_POINTS:
        return {
            "success": False,
            "reason": f"Minimum redemption is {config.MIN_REDEEM_POINTS} points"
        }

    if points_to_redeem % 50 != 0:
        return {
            "success": False,
            "reason": "Points must be in multiples of 50"
        }

    # Find valid earn entries that have not expired
    valid_entries = []

    for entry in earn_entries:
        if entry["expires_at"] >= today:
            available_points = entry["points"] - entry["used_points"]

            if available_points > 0:
                valid_entries.append({
                    "points": available_points,
                    "created_at": entry["created_at"],
                    "source_ref": entry["source_ref"]
                })

    # Sort entries from oldest to newest
    valid_entries.sort(key=lambda entry: entry["created_at"])

    # Calculate total available points
    available = 0

    for entry in valid_entries:
        available += entry["points"]

    # Check whether the member has enough points
    if points_to_redeem > available:
        return {
            "success": False,
            "reason": "Insufficient points",
            "available_points": available
        }

    # Consume the oldest points first
    remaining = points_to_redeem
    allocations = []

    for entry in valid_entries:
        if remaining == 0:
            break

        take = min(entry["points"], remaining)

        allocations.append({
            "source_ref": entry["source_ref"],
            "points_used": take,
            "earned_date": entry["created_at"]
        })

        remaining -= take

    # Calculate redemption value and remaining balance
    inr_value = Decimal(points_to_redeem) * Decimal(
        str(config.POINT_VALUE_INR)
    )

    remaining_balance = available - points_to_redeem

    return {
        "success": True,
        "points_redeemed": points_to_redeem,
        "inr_value": inr_value,
        "available_points": available,
        "remaining_balance": remaining_balance,
        "allocations": allocations
    }
