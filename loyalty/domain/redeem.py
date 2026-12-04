
from datetime import datetime
import uuid

from models.points_ledger import PointsLedger


MIN_REDEMPTION = 200
REDEMPTION_MULTIPLE = 50


def redeem_points(ledger, member_id, points, now=None):
    """
    Redeem loyalty points using FIFO.

    Minimum redemption: 200
    Redemption multiple: 50

    Returns:
        New PointsLedger redeem entry.

    Raises:
        ValueError: If redemption is invalid.
    """

    # Step 1: Validate requested points
    if not isinstance(points, int) or isinstance(points, bool):
        raise ValueError("Points must be an integer")

    if points < MIN_REDEMPTION:
        raise ValueError("Minimum redemption is 200 points")

    if points % REDEMPTION_MULTIPLE != 0:
        raise ValueError("Points must be in multiples of 50")

    now = now or datetime.now()

    # Step 2: Get member's ledger entries
    member_entries = [
        entry for entry in ledger
        if entry.member_id == member_id
    ]

    # Step 3: Get earn entries
    earn_entries = [
        entry for entry in member_entries
        if entry.entry_type == "earn"
        and entry.created_at <= now
    ]

    # Step 4: Sort earn entries by oldest first
    earn_entries.sort(key=lambda entry: entry.created_at)

    # Step 5: Initialize available points for each earn entry
    available = {
        entry.entry_id: entry.points
        for entry in earn_entries
    }

    # Step 6: Get previous redeem and reverse entries
    debit_entries = [
        entry for entry in member_entries
        if entry.entry_type in ("redeem", "reverse")
        and entry.points < 0
        and entry.created_at <= now
    ]

    debit_entries.sort(key=lambda entry: entry.created_at)

    # Step 7: Deduct previous redemptions using FIFO
    for debit in debit_entries:

        remaining_debit = abs(debit.points)

        for earn in earn_entries:

            if remaining_debit <= 0:
                break

            # Earn must exist and be valid when the debit happened
            if earn.created_at > debit.created_at:
                continue

            if (
                earn.expires_at is not None
                and earn.expires_at <= debit.created_at
            ):
                continue

            take = min(
                available[earn.entry_id],
                remaining_debit
            )

            available[earn.entry_id] -= take
            remaining_debit -= take

    # Step 8: Remove expired earn points
    valid_available = {}

    for earn in earn_entries:

        if (
            earn.expires_at is None
            or earn.expires_at > now
        ):
            valid_available[earn.entry_id] = available[earn.entry_id]

    # Step 9: Calculate total available balance
    total_available = sum(valid_available.values())

    # Step 10: Check sufficient balance
    if points > total_available:
        raise ValueError(
            f"Insufficient points. Available: {total_available}"
        )

    # Step 11: Consume points using FIFO
    remaining = points

    for earn in earn_entries:

        if remaining <= 0:
            break

        if earn.entry_id not in valid_available:
            continue

        entry_available = valid_available[earn.entry_id]

        take = min(entry_available, remaining)

        valid_available[earn.entry_id] -= take
        remaining -= take

    # Step 12: Create redeem ledger entry
    redeem_entry = PointsLedger(
        entry_id=uuid.uuid4(),
        member_id=member_id,
        entry_type="redeem",
        points=-points,
        source_ref="CLI_REDEMPTION",
        created_at=now
    )
    # Step 13: Return new entry
    return redeem_entry
