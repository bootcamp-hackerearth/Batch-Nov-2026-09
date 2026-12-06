"""F-02 Redeem points (FIFO, oldest unexpired earned points first)."""
import uuid
from datetime import datetime

from domain.errors import InsufficientBalanceError, StackingNotAllowedError
from domain.ledger import (
    allocate_ledger,
    as_of,
    get_available_points,
    is_expired,
)
from domain.rules import calculate_redemption_value, validate_redemption_points
from models.points_ledger import PointsLedger


def plan_fifo_consumption(ledger, member_id, points, now=None):
    """Which earn entries a redemption of `points` would consume, oldest first."""
    now = now or datetime.now()
    buckets = allocate_ledger(as_of(ledger, now), member_id)
    live = sorted(
        (
            b for b in buckets.values()
            if b["remaining"] > 0 and not is_expired(b["expires_at"], now)
        ),
        key=lambda b: b["entry"].created_at,
    )
    plan, remaining = [], points
    for bucket in live:
        if remaining <= 0:
            break
        take = min(bucket["remaining"], remaining)
        plan.append(
            {
                "earn_entry_id": bucket["entry"].entry_id,
                "earned_at": bucket["entry"].created_at,
                "points_taken": take,
            }
        )
        remaining -= take
    return plan


def redeem_points(ledger, member_id, points, now=None, source_ref=None, campaign_id=None):
    """
    Validate and build the redeem entry (points are negative).  The ledger
    is not modified - the caller appends the returned entry.

    Raises InvalidInputError (422)       below minimum / not a multiple of 50
           InsufficientBalanceError (409) more points than are available
           StackingNotAllowedError (422)  second redemption on one transaction
    """
    validate_redemption_points(points)
    now = now or datetime.now()

    if source_ref is not None and any(
        e.entry_type == "redeem"
        and e.member_id == member_id
        and e.source_ref == source_ref
        for e in ledger
    ):
        raise StackingNotAllowedError(
            "stacking not allowed: only one points redemption per transaction"
        )

    available = get_available_points(ledger, member_id, now)
    if points > available:
        raise InsufficientBalanceError(f"insufficient balance: available {available}")

    return PointsLedger(
        entry_id=uuid.uuid4(),
        member_id=member_id,
        entry_type="redeem",
        points=-points,
        source_ref=source_ref or f"REDEEM-{uuid.uuid4().hex[:8]}",
        campaign_id=campaign_id,
        created_at=now,
    )


def redeem_points_with_summary(
    ledger, member_id, points, now=None, source_ref=None, campaign_id=None
):
    """Same as redeem_points but also returns inr_value, new balance and the FIFO plan (T-02)."""
    now = now or datetime.now()
    entry = redeem_points(ledger, member_id, points, now, source_ref, campaign_id)
    return {
        "entry": entry,
        "points_redeemed": points,
        "inr_value": calculate_redemption_value(points),
        "balance": get_available_points(list(ledger) + [entry], member_id, now),
        "fifo": plan_fifo_consumption(ledger, member_id, points, now),
    }
