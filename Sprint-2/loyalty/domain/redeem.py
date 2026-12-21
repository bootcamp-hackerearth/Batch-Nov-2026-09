
from datetime import date, timedelta

from loyalty.models.points_ledger import PointsLedger
from loyalty.models.points_redemption_allocation import (
    PointsRedemptionAllocation
)


# Finds the remaining points in each unexpired earning entry using FIFO.
def get_available_earn_entries(member_id, as_of=None):
    if as_of is None:
        as_of = date.today()

    earn_entries = PointsLedger.query.filter_by(
        member_id=member_id,
        entry_type="earn"
    ).filter(
        PointsLedger.points > 0
    ).order_by(
        PointsLedger.created_at.asc(),
        PointsLedger.entry_id.asc()
    ).all()

    if not earn_entries:
        return []

    earn_entry_ids = [entry.entry_id for entry in earn_entries]

    allocations = PointsRedemptionAllocation.query.filter(
        PointsRedemptionAllocation.earn_entry_id.in_(earn_entry_ids)
    ).all()

    # Calculate the points still consumed by redemptions.
    allocated_points = {}

    for allocation in allocations:
        net_allocated = (
            allocation.points_allocated - allocation.points_reversed
        )

        earn_id = allocation.earn_entry_id

        allocated_points[earn_id] = (
            allocated_points.get(earn_id, 0) + net_allocated
        )

    # Consider only negative entries that reverse earned points.
    reverse_entries = PointsLedger.query.filter_by(
        member_id=member_id,
        entry_type="reverse"
    ).filter(
        PointsLedger.points < 0
    ).all()

    reversed_points = {}

    for reverse_entry in reverse_entries:
        source_ref = reverse_entry.source_ref

        reversed_points[source_ref] = (
            reversed_points.get(source_ref, 0)
            + abs(reverse_entry.points)
        )

    available_entries = []

    for entry in earn_entries:
        if entry.expires_at is not None and entry.expires_at < as_of:
            continue

        consumed = allocated_points.get(entry.entry_id, 0)
        reversed_amount = reversed_points.get(entry.source_ref, 0)

        remaining = max(
            0,
            entry.points - consumed - reversed_amount
        )

        if remaining > 0:
            available_entries.append({
                "entry": entry,
                "remaining_points": remaining
            })

    return available_entries


# Calculates the total unexpired and unredeemed points.
def get_available_balance(member_id, as_of=None):
    earn_entries = get_available_earn_entries(member_id, as_of)

    return sum(
        item["remaining_points"]
        for item in earn_entries
    )


# Calculates the remaining points that will expire within 30 days.
def get_expiring_points(member_id, as_of=None):
    if as_of is None:
        as_of = date.today()

    end_date = as_of + timedelta(days=30)

    earn_entries = get_available_earn_entries(member_id, as_of)

    return sum(
        item["remaining_points"]
        for item in earn_entries
        if (
            item["entry"].expires_at is not None
            and as_of <= item["entry"].expires_at <= end_date
        )
    )
