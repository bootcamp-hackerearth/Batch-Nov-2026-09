
from datetime import datetime
import uuid

from models.points_ledger import PointsLedger


def redeem_points(ledger, member_id, points, now=None):
    """
    Redeem points using FIFO (First In, First Out).

    Args:
        ledger: List of PointsLedger objects.
        member_id: Member requesting redemption.
        points: Number of points to redeem.
        now: Current datetime (useful for testing).

    Returns:
        New redeem ledger entry.

    Raises:
        ValueError: If requested points are invalid.
        Exception: If insufficient points are available.
    """

    if not isinstance(points, int) or isinstance(points, bool) or points <= 0:
        raise ValueError("Points must be a positive integer")

    now = now or datetime.now()

    # Step 1: Get all entries belonging to this member
    member_entries = [
        entry for entry in ledger
        if entry.member_id == member_id
    ]

    # Step 2: Get valid earn entries (not expired)
    earn_entries = [
        entry for entry in member_entries
        if entry.entry_type == "earn"
        and (entry.expires_at is None or entry.expires_at > now)
    ]

    # Step 3: Sort earn entries by creation date (oldest first)
    earn_entries.sort(key=lambda entry: entry.created_at)

    # Step 4: Calculate available points in each earn entry
    available = {
        entry.entry_id: entry.points
        for entry in earn_entries
    }

    # Step 5: Apply existing redeem and reverse entries
    debit_entries = [
        entry for entry in member_entries
        if entry.entry_type in ("redeem", "reverse")
        and entry.points < 0
    ]

    # Consume previously redeemed points using FIFO
    for debit in debit_entries:
        remaining_debit = abs(debit.points)

        for earn in earn_entries:
            if remaining_debit <= 0:
                break

            take = min(available[earn.entry_id], remaining_debit)

            available[earn.entry_id] -= take
            remaining_debit -= take

    # Step 6: Calculate total available balance
    total_available = sum(available.values())

    # Step 7: Reject if insufficient points
    if points > total_available:
        raise ValueError(
            f"Insufficient points. Available: {total_available}"
        )

    # Step 8: Consume points using FIFO
    remaining = points

    for earn in earn_entries:

        if remaining <= 0:
            break

        entry_available = available[earn.entry_id]

        take = min(entry_available, remaining)

        available[earn.entry_id] -= take
        remaining -= take

    # Step 9: Create a redeem ledger entry
    redeem_entry = PointsLedger(
        entry_id=uuid.uuid4(),
        member_id=member_id,
        entry_type="redeem",
        points=-points,
        source_ref="CLI_REDEMPTION",
        created_at=now
    )

    # Step 10: Return new entry (do not modify original ledger)
    return redeem_entry
