"""F-01: Earn points (R-01, R-03)."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import math
from typing import Optional, Sequence
from uuid import UUID

from config import EXPIRY_DAYS, POINTS_PER_100_INR
from domain.models import PointsLedger
from domain.redeem import get_balance


class InvalidEarnAmountError(ValueError):
    """Raised when net_amount_inr is negative (422)."""


@dataclass(frozen=True)
class EarnResult:
    """Result of earning points for a transaction."""

    earn_entry: Optional[PointsLedger]
    points_earned: int
    balance: int
    already_recorded: bool


def calculate_net_amount(
    grand_total: Decimal,
    tax: Decimal = Decimal("0"),
    discounts: Decimal = Decimal("0"),
    coupons: Decimal = Decimal("0"),
) -> Decimal:
    """Compute net amount = grand_total minus tax, after discounts and coupons."""
    return Decimal(grand_total) - Decimal(tax) - Decimal(discounts) - Decimal(coupons)


def calculate_earn_points(
    net_amount_inr: Decimal | int | float,
    points_per_100_inr: int = POINTS_PER_100_INR,
) -> int:
    """F-01 / R-01: Points = floor(net_amount / 100) * POINTS_PER_100_INR."""
    amount = Decimal(str(net_amount_inr))
    if amount < 0:
        raise InvalidEarnAmountError("net_amount_inr must not be negative")
    return math.floor(amount / Decimal("100")) * points_per_100_inr


def earn_points(
    member_id: UUID,
    source_ref: str,
    net_amount_inr: Decimal | int | float,
    entries: Sequence[PointsLedger] = (),
    earn_date: Optional[date] = None,
    campaign_id: Optional[str] = None,
    points_per_100_inr: int = POINTS_PER_100_INR,
    expiry_days: int = EXPIRY_DAYS,
) -> EarnResult:
    """Earn points for a transaction, idempotent on (member_id, source_ref)."""
    effective_date = earn_date or datetime.now(timezone.utc).date()

    # Idempotency check on (member_id, source_ref)
    for entry in entries:
        if entry.member_id == member_id and entry.entry_type == "earn" and entry.source_ref == source_ref:
            current_balance = get_balance(member_id, entries, effective_date)
            return EarnResult(
                earn_entry=entry,
                points_earned=entry.points,
                balance=current_balance,
                already_recorded=True,
            )

    points_earned = calculate_earn_points(net_amount_inr, points_per_100_inr=points_per_100_inr)
    current_balance = get_balance(member_id, entries, effective_date)

    earn_entry: Optional[PointsLedger] = None
    if points_earned > 0:
        now_time = datetime.now(timezone.utc).timetz()
        earn_entry = PointsLedger(
            member_id=member_id,
            entry_type="earn",
            points=points_earned,
            source_ref=source_ref,
            campaign_id=campaign_id,
            created_at=datetime.combine(effective_date, now_time) if earn_date is not None else datetime.now(timezone.utc),
            expires_at=effective_date + timedelta(days=expiry_days),
        )

    return EarnResult(
        earn_entry=earn_entry,
        points_earned=points_earned,
        balance=current_balance + points_earned,
        already_recorded=False,
    )
