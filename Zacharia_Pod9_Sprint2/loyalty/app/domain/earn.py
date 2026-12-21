"""Domain logic for earning loyalty points (F-01, R-01, R-03)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from flask import current_app
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.domain.ledger import get_member_balance
from app.errors import ApiError
from app.extensions import db
from app.models import Member, PointsLedger


@dataclass(frozen=True)
class EarnResult:
    """Result returned after processing a loyalty earn request."""

    points_earned: int
    balance: int
    created: bool


def calculate_earned_points(net_amount_inr: Decimal, points_per_100_inr: int) -> int:
    """Compute points = floor(net_amount / 100) * rate using exact Decimal math (F-01, R-01)."""
    if net_amount_inr < Decimal("0"):
        raise ApiError(
            message="Request validation failed.",
            status_code=422,
            error="validation_error",
            details={"net_amount_inr": ["Amount must be non-negative."]},
        )
    hundreds = int(net_amount_inr // Decimal("100"))
    return hundreds * points_per_100_inr


def earn_points(
    *,
    member_id: str,
    source_ref: str,
    net_amount_inr: Decimal,
    campaign_id: str | None = None,
    earn_date: date | None = None,
) -> EarnResult:
    """Credit points for a completed transaction, idempotently on (member_id, source_ref)."""
    points_per_100 = int(current_app.config.get("POINTS_PER_100_INR", 1))
    expiry_days = int(current_app.config.get("EXPIRY_DAYS", 365))

    member = db.session.get(Member, member_id)
    if member is None:
        raise ApiError(
            message="Member not found.",
            status_code=404,
            error="not_found",
            details={"member_id": [f"Unknown member_id '{member_id}'."]},
        )

    existing = db.session.execute(
        select(PointsLedger).where(
            PointsLedger.member_id == member_id,
            PointsLedger.entry_type == "earn",
            PointsLedger.source_ref == source_ref,
        )
    ).scalar_one_or_none()
    if existing is not None:
        return EarnResult(
            points_earned=existing.points,
            balance=get_member_balance(member_id),
            created=False,
        )

    points_earned = calculate_earned_points(net_amount_inr, points_per_100)
    if points_earned == 0:
        # Ledger chk_ledger_points_sign requires earn > 0; net amounts < 100 INR earn 0 points.
        return EarnResult(
            points_earned=0,
            balance=get_member_balance(member_id),
            created=True,
        )

    effective_date = earn_date or date.today()
    entry = PointsLedger(
        member_id=member_id,
        entry_type="earn",
        points=points_earned,
        source_ref=source_ref,
        campaign_id=campaign_id,
        expires_at=effective_date + timedelta(days=expiry_days),
    )

    try:
        db.session.add(entry)
        db.session.commit()
    except IntegrityError:
        # Handle concurrent identical earn calls cleanly via idempotency lookup.
        db.session.rollback()
        replay = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.entry_type == "earn",
                PointsLedger.source_ref == source_ref,
            )
        ).scalar_one_or_none()
        if replay is not None:
            return EarnResult(
                points_earned=replay.points,
                balance=get_member_balance(member_id),
                created=False,
            )
        raise

    return EarnResult(
        points_earned=points_earned,
        balance=get_member_balance(member_id),
        created=True,
    )
