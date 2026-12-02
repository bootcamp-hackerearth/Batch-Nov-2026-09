from datetime import date, datetime, timezone
from decimal import Decimal
from typing import List, Tuple
from uuid import UUID

from domain.models import PointsLedger

MIN_REDEEM_POINTS = 200
REDEEM_MULTIPLE = 50
POINT_VALUE_INR = Decimal("0.25")


class InvalidRedemptionError(ValueError):
    """Violates F-02 / R-02 rules (maps to HTTP 422)."""


class InsufficientBalanceError(Exception):
    """Requested points exceed available balance (maps to HTTP 409)."""


def redeem_points_fifo(
    member_id: UUID,
    points_to_redeem: int,
    source_ref: str,
    ledger_entries: List[PointsLedger],
    as_of: datetime | None = None,
) -> Tuple[PointsLedger, Decimal, int]:
    """
    Pure function implementing TDD Section 15: Points redemption with FIFO (F-02).
    Returns: (new_redeem_entry, inr_value, updated_balance)
    """
    now = as_of or datetime.now(timezone.utc)
    today: date = now.date()

    # 1. Validate F-02 / R-02 rules (minimum 200, multiples of 50)
    if points_to_redeem < MIN_REDEEM_POINTS or points_to_redeem % REDEEM_MULTIPLE != 0:
        raise InvalidRedemptionError(
            f"Redemption must be at least {MIN_REDEEM_POINTS} points and a multiple of {REDEEM_MULTIPLE}."
        )

    # 2. Filter member's entries & sort unexpired earns oldest-first (FIFO)
    member_entries = [e for e in ledger_entries if e.member_id == member_id]
    unexpired_earns = sorted(
        [
            e
            for e in member_entries
            if e.entry_type == "earn"
            and (e.expires_at is None or e.expires_at >= today)
        ],
        key=lambda e: e.created_at,
    )

    total_prior_debits = sum(
        abs(e.points)
        for e in member_entries
        if e.entry_type in ("redeem", "reverse")
    )

    # 3. Calculate available balance by replaying prior debits FIFO
    debit_to_allocate = total_prior_debits
    earn_buckets: List[int] = []
    for earn in unexpired_earns:
        consumed = min(earn.points, debit_to_allocate)
        debit_to_allocate -= consumed
        earn_buckets.append(earn.points - consumed)

    available = sum(earn_buckets)

    # 4. Reject if points > available (maps to HTTP 409)
    if points_to_redeem > available:
        raise InsufficientBalanceError(
            f"Insufficient balance: requested {points_to_redeem}, available {available}."
        )

    # 5. Consume oldest unexpired earn buckets first (FIFO)
    remaining = points_to_redeem
    for bucket_available in earn_buckets:
        if remaining <= 0:
            break
        take = min(bucket_available, remaining)
        remaining -= take

    # 6. Return new append-only redeem entry, INR value, and updated balance
    redeem_entry = PointsLedger(
        member_id=member_id,
        entry_type="redeem",
        points=-points_to_redeem,
        source_ref=source_ref,
        created_at=now,
    )

    inr_value = (Decimal(points_to_redeem) * POINT_VALUE_INR).quantize(Decimal("0.01"))
    updated_balance = available - points_to_redeem

    return redeem_entry, inr_value, updated_balance


if __name__ == "__main__":
    # Quick verification for Test Case T-02 (Balance 500, redeem 200 -> 50.00 INR, balance 300)
    from uuid import uuid4

    m_id = uuid4()
    sample_ledger = [
        PointsLedger(member_id=m_id, entry_type="earn", points=500, source_ref="ORD-1")
    ]
    entry, value, new_balance = redeem_points_fifo(m_id, 200, "RED-1", sample_ledger)
    print(f"Entry: {entry.points} pts | Value: {value} INR | New Balance: {new_balance}")