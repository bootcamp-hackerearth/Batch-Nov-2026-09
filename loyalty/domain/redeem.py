"""F-02: Points redemption with FIFO (TDD Section 15)."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Callable, Optional, Sequence
from uuid import UUID

from config import MIN_REDEEM_POINTS, POINT_VALUE_INR
from domain.models import PointsLedger


class InvalidRedemptionError(ValueError):
    """Raised when requested points violate R-02 (minimum 200, multiples of 50)."""


class DuplicateRedemptionError(InvalidRedemptionError):
    """Raised when R-05 is violated (at most one points redemption per transaction)."""


class InsufficientBalanceError(Exception):
    """Raised when requested points exceed available balance (409)."""


@dataclass(frozen=True)
class RedemptionResult:
    """Output of pure FIFO points redemption."""

    redeem_entry: PointsLedger
    inr_value: Decimal
    balance: int
    allocations: tuple[tuple[UUID, int], ...]


@dataclass
class _EarnBucket:
    entry: PointsLedger
    remaining: int


def _deduct(
    buckets: list[_EarnBucket],
    amount: int,
    can_use: Callable[[_EarnBucket], bool],
) -> int:
    """Deduct up to `amount` FIFO from matching buckets and return leftover amount."""
    for b in buckets:
        if amount <= 0:
            break
        if b.remaining > 0 and can_use(b):
            take = min(b.remaining, amount)
            b.remaining -= take
            amount -= take
    return amount


def _simulate_earn_buckets(
    member_id: UUID,
    entries: Sequence[PointsLedger],
) -> list[_EarnBucket]:
    """Replay a member's ledger chronologically and return remaining earn buckets."""
    member_entries = sorted(
        (e for e in entries if e.member_id == member_id),
        key=lambda e: e.created_at,
    )

    buckets: list[_EarnBucket] = []
    for entry in member_entries:
        entry_date = entry.created_at.date()
        if entry.entry_type == "earn":
            buckets.append(_EarnBucket(entry=entry, remaining=entry.points))
        elif entry.entry_type == "redeem":
            _deduct(buckets, -entry.points, lambda b: b.entry.expires_at is None or b.entry.expires_at >= entry_date)
        elif entry.entry_type == "expire":
            _deduct(buckets, -entry.points, lambda b: b.entry.expires_at is not None and b.entry.expires_at < entry_date)
        elif entry.entry_type == "reverse" and entry.points < 0:
            leftover = _deduct(buckets, -entry.points, lambda b: b.entry.source_ref == entry.source_ref)
            if leftover > 0:
                _deduct(buckets, leftover, lambda _: True)
        elif entry.entry_type == "reverse" and entry.points > 0:
            to_restore = entry.points
            for b in reversed(buckets):
                if to_restore <= 0:
                    break
                give = min(b.entry.points - b.remaining, to_restore)
                b.remaining += give
                to_restore -= give

    return buckets


def _available_unexpired_buckets(
    member_id: UUID,
    entries: Sequence[PointsLedger],
    as_of_date: date,
) -> list[_EarnBucket]:
    """Derive unconsumed, unexpired earn buckets in chronological FIFO order."""
    return [
        b for b in _simulate_earn_buckets(member_id, entries)
        if b.remaining > 0 and (b.entry.expires_at is None or b.entry.expires_at >= as_of_date)
    ]


def get_balance(
    member_id: UUID,
    entries: Sequence[PointsLedger],
    as_of_date: Optional[date] = None,
) -> int:
    """Return non-negative available points balance for a member (R-03)."""
    effective_date = as_of_date or datetime.now(timezone.utc).date()
    return max(0, sum(b.remaining for b in _available_unexpired_buckets(member_id, entries, effective_date)))


def redeem_points_fifo(
    member_id: UUID,
    points: int,
    source_ref: str,
    entries: Sequence[PointsLedger],
    as_of_date: Optional[date] = None,
    min_redeem_points: int = MIN_REDEEM_POINTS,
    point_value_inr: float = POINT_VALUE_INR,
) -> RedemptionResult:
    """Pure implementation of TDD Section 15: Points redemption with FIFO (F-02)."""
    if isinstance(points, bool) or not isinstance(points, int) or points < min_redeem_points or points % 50 != 0:
        raise InvalidRedemptionError(f"points must be at least {min_redeem_points} and a multiple of 50")

    if any(
        e.member_id == member_id and e.entry_type == "redeem" and e.source_ref == source_ref
        for e in entries
    ):
        raise DuplicateRedemptionError("at most one points redemption per transaction")

    effective_date = as_of_date or datetime.now(timezone.utc).date()
    unexpired_buckets = _available_unexpired_buckets(member_id, entries, effective_date)
    available = max(0, sum(b.remaining for b in unexpired_buckets))

    if points > available:
        raise InsufficientBalanceError(f"insufficient balance: requested {points}, available {available}")

    remaining = points
    allocations: list[tuple[UUID, int]] = []
    for bucket in unexpired_buckets:
        if remaining <= 0:
            break
        take = min(bucket.remaining, remaining)
        allocations.append((bucket.entry.entry_id, take))
        remaining -= take

    redeem_entry = PointsLedger(
        member_id=member_id,
        entry_type="redeem",
        points=-points,
        source_ref=source_ref,
    )
    inr_value = (Decimal(points) * Decimal(str(point_value_inr))).quantize(Decimal("0.01"))

    return RedemptionResult(
        redeem_entry=redeem_entry,
        inr_value=inr_value,
        balance=available - points,
        allocations=tuple(allocations),
    )
