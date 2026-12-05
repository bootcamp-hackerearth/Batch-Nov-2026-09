
from datetime import timedelta
from models.points_ledger import PointsLedger


def calculate_expiry_date(created_at):
    """Points expire 365 days after earning."""
    return created_at + timedelta(days=365)


def create_expiry_entries(ledger, now):
    """
    Find expired earn entries and create expiry entries
    for their remaining unredeemed points.
    """
    available = {}

    # Initialize earned points.
    for entry in ledger:
        if entry.entry_type == "earn":
            available[entry.entry_id] = {
                "entry": entry,
                "remaining": entry.points,
                "expires_at": entry.expires_at or
                calculate_expiry_date(entry.created_at)
            }

    # Apply previous redemptions and expiries.
    for entry in ledger:
        if entry.entry_type == "redeem":
            points_to_redeem = abs(entry.points)

            eligible = sorted(
                [
                    item for item in available.values()
                    if item["entry"].member_id == entry.member_id
                    and item["entry"].created_at <= entry.created_at
                    and item["expires_at"] > entry.created_at
                ],
                key=lambda item: item["entry"].created_at
            )

            for item in eligible:
                used = min(item["remaining"], points_to_redeem)
                item["remaining"] -= used
                points_to_redeem -= used

                if points_to_redeem == 0:
                    break

        elif entry.entry_type == "expire":
            for item in available.values():
                if str(item["entry"].entry_id) == str(entry.source_ref):
                    item["remaining"] = max(
                        0, item["remaining"] + entry.points
                    )
                    break

    # Create expiry entries for remaining expired points.
    expiry_entries = []

    for earn_id, item in available.items():
        remaining = item["remaining"]

        if item["expires_at"] <= now and remaining > 0:
            expiry_entries.append(
                PointsLedger(
                    member_id=item["entry"].member_id,
                    entry_type="expire",
                    points=-remaining,
                    source_ref=str(earn_id),
                    campaign_id=item["entry"].campaign_id,
                    created_at=now
                )
            )

    return expiry_entries
