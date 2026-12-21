"""Shared points ledger balance, FIFO lot allocation, and redemption logic (F-02, R-02, R-03)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from flask import current_app
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.errors import ApiError
from app.extensions import db
from app.models import Member, PointsLedger


@dataclass
class EarnLot:
    """Tracks remaining unconsumed points for a single earn entry."""

    entry_id: str
    points_earned: int
    remaining: int
    expires_at: date


@dataclass(frozen=True)
class BalanceSummary:
    """Snapshot of a member's balance, tier, and 30-day expiring points."""

    balance: int
    available_unexpired: int
    tier: str
    expiring_30d: int
    lots: list[EarnLot]


@dataclass(frozen=True)
class RedeemResult:
    """Result returned after processing a loyalty point redemption."""

    inr_value: float
    balance: int


def get_member_balance(member_id: str) -> int:
    """Return total ledger points balance for a member (never negative per R-03)."""
    total = db.session.execute(
        select(func.coalesce(func.sum(PointsLedger.points), 0)).where(
            PointsLedger.member_id == member_id
        )
    ).scalar_one()
    return max(0, int(total))


def _deduct_fifo(lots: list[EarnLot], amount: int, eligible_fn) -> int:
    """Consume points from eligible lots in FIFO order; return unallocated remainder."""
    remaining_to_take = amount
    for lot in lots:
        if remaining_to_take <= 0:
            break
        if lot.remaining > 0 and eligible_fn(lot):
            take = min(lot.remaining, remaining_to_take)
            lot.remaining -= take
            remaining_to_take -= take
    return remaining_to_take


def compute_balance_summary(member: Member, as_of_date: date | None = None) -> BalanceSummary:
    """Compute FIFO lot allocations, available balance, and expiring_30d for a member."""
    today = as_of_date or date.today()
    entries = db.session.execute(
        select(PointsLedger)
        .where(PointsLedger.member_id == member.member_id)
        .order_by(PointsLedger.created_at.asc(), PointsLedger.entry_id.asc())
    ).scalars().all()

    lots: list[EarnLot] = []
    lot_by_id: dict[str, EarnLot] = {}

    for entry in entries:
        if entry.entry_type == "earn":
            lot = EarnLot(
                entry_id=entry.entry_id,
                points_earned=entry.points,
                remaining=entry.points,
                expires_at=entry.expires_at,  # type: ignore[arg-type]
            )
            lots.append(lot)
            lot_by_id[entry.entry_id] = lot
        elif entry.entry_type == "expire":
            to_expire = abs(entry.points)
            # If expiry entry names a specific earn lot (expire:<entry_id>), consume it first.
            if entry.source_ref.startswith("expire:"):
                target_id = entry.source_ref.split("expire:", 1)[1]
                target = lot_by_id.get(target_id)
                if target is not None and target.remaining > 0:
                    take = min(target.remaining, to_expire)
                    target.remaining -= take
                    to_expire -= take
            if to_expire > 0:
                leftover = _deduct_fifo(lots, to_expire, lambda lot: lot.expires_at < today)
                if leftover > 0:
                    _deduct_fifo(lots, leftover, lambda _lot: True)
        elif entry.entry_type == "redeem":
            to_redeem = abs(entry.points)
            redeem_date = entry.created_at.date() if entry.created_at else today
            leftover = _deduct_fifo(lots, to_redeem, lambda lot: lot.expires_at >= redeem_date)
            if leftover > 0:
                _deduct_fifo(lots, leftover, lambda _lot: True)
        elif entry.entry_type == "reverse":
            if entry.points < 0:
                _deduct_fifo(lots, abs(entry.points), lambda _lot: True)
            elif entry.points > 0:
                lots.append(
                    EarnLot(
                        entry_id=entry.entry_id,
                        points_earned=entry.points,
                        remaining=entry.points,
                        expires_at=today + timedelta(days=365),
                    )
                )

    ledger_balance = max(0, sum(entry.points for entry in entries))
    available_unexpired = sum(lot.remaining for lot in lots if lot.expires_at >= today)
    window_end = today + timedelta(days=30)
    expiring_30d = sum(
        lot.remaining for lot in lots if today <= lot.expires_at <= window_end
    )

    return BalanceSummary(
        balance=ledger_balance,
        available_unexpired=min(ledger_balance, available_unexpired),
        tier=member.tier,
        expiring_30d=expiring_30d,
        lots=lots,
    )


def redeem_points(
    *,
    member_id: str,
    points: int,
    source_ref: str,
    as_of_date: date | None = None,
) -> RedeemResult:
    """Redeem points in FIFO order using a pessimistic row lock on the member (F-02, T-03)."""
    min_points = int(current_app.config.get("MIN_REDEEM_POINTS", 200))
    step_points = int(current_app.config.get("REDEEM_STEP_POINTS", 50))
    point_value_inr = Decimal(str(current_app.config.get("POINT_VALUE_INR", "0.25")))

    if points < min_points or points % step_points != 0:
        raise ApiError(
            message="Request validation failed.",
            status_code=422,
            error="validation_error",
            details={
                "points": [
                    f"Points must be at least {min_points} and a multiple of {step_points}."
                ]
            },
        )

    try:
        # On SQLite, acquire a RESERVED write lock upfront when starting a fresh transaction
        # because SQLite ignores FOR UPDATE; on MySQL/Postgres, SELECT ... FOR UPDATE locks the row.
        if db.session.get_bind().dialect.name == "sqlite" and not db.session().in_transaction():
            conn = db.session.connection()
            raw_conn = conn.connection.dbapi_connection
            if not getattr(raw_conn, "in_transaction", False):
                conn.exec_driver_sql("BEGIN IMMEDIATE")

        # Lock member row (SELECT ... FOR UPDATE) to serialize concurrent redemptions (T-03)
        member = db.session.execute(
            select(Member).where(Member.member_id == member_id).with_for_update()
        ).scalar_one_or_none()
        if member is None:
            db.session.rollback()
            raise ApiError(
                message="Member not found.",
                status_code=404,
                error="not_found",
                details={"member_id": [f"Unknown member_id '{member_id}'."]},
            )

        summary = compute_balance_summary(member, as_of_date=as_of_date)
        if points > summary.available_unexpired:
            db.session.rollback()
            raise ApiError(
                message="Insufficient points balance.",
                status_code=409,
                error="insufficient_balance",
                details={
                    "points": [
                        f"Requested {points} points, but only {summary.available_unexpired} available."
                    ]
                },
            )

        # Allocate FIFO across unexpired earn lots (TDD Section 15)
        remaining = points
        today = as_of_date or date.today()
        for lot in summary.lots:
            if remaining <= 0:
                break
            if lot.remaining > 0 and lot.expires_at >= today:
                take = min(lot.remaining, remaining)
                remaining -= take

        entry = PointsLedger(
            member_id=member_id,
            entry_type="redeem",
            points=-points,
            source_ref=source_ref,
        )
        db.session.add(entry)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            message="Points already redeemed for this transaction reference.",
            status_code=409,
            error="conflict",
            details={"source_ref": [f"Duplicate redemption for source_ref '{source_ref}'."]},
        ) from exc
    except ApiError:
        raise
    except Exception:
        db.session.rollback()
        raise

    inr_value = (Decimal(points) * point_value_inr).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    new_balance = summary.balance - points
    return RedeemResult(inr_value=float(inr_value), balance=max(0, new_balance))
