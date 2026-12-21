"""Domain logic for coupon validation, stacking rules, discount math, and redemption (F-04..F-06)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError

from app.errors import ApiError
from app.extensions import db
from app.models import Coupon, CouponRedemption, Member
from app.schemas.coupons import BasketItemSchema


@dataclass(frozen=True)
class CouponValidationResult:
    """Outcome of validating a coupon against a member and basket."""

    valid: bool
    discount_inr: float
    reason: str | None


def calculate_coupon_discount(
    coupon: Coupon,
    basket_total_inr: Decimal,
    items: list[BasketItemSchema],
) -> Decimal:
    """Calculate discount INR according to TDD Section 15 for all three coupon types."""
    if coupon.type == "percent_off":
        raw = (basket_total_inr * Decimal(coupon.value) / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return min(raw, basket_total_inr)

    if coupon.type == "fixed_off":
        return min(Decimal(coupon.value), basket_total_inr).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    # buy_x_get_y: cheapest_unit_price * free_units (where value specifies free_units Y).
    total_qty = sum(item.qty for item in items)
    free_units = int(coupon.value)
    if total_qty <= free_units or not items:
        return Decimal("0.00")
    cheapest_unit_price = min(item.unit_price for item in items)
    raw = (cheapest_unit_price * Decimal(free_units)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return min(raw, basket_total_inr)


def _check_stacking_violation(coupon: Coupon, other_codes: list[str]) -> bool:
    """Return True if adding `coupon` alongside `other_codes` violates R-05 / F-05."""
    cleaned_others = [c.strip() for c in other_codes if c and c.strip()]
    if not cleaned_others:
        return False

    if coupon.code in cleaned_others:
        return True

    other_coupons = db.session.execute(
        select(Coupon).where(Coupon.code.in_(cleaned_others))
    ).scalars().all()

    # R-05: At most one non-stackable coupon per transaction (F-05: at most one percent_off/fixed_off
    # non-stackable coupon plus any number of stackable coupons).
    non_stackable_others = [c for c in other_coupons if not c.stackable]
    if len(non_stackable_others) > 1:
        return True
    if not coupon.stackable and len(non_stackable_others) >= 1:
        return True
    return False


def validate_coupon(
    *,
    code: str,
    member_id: str,
    basket_total_inr: Decimal,
    items: list[BasketItemSchema],
    other_coupons: list[str],
    today: date | None = None,
) -> CouponValidationResult:
    """Validate a coupon for a member and basket in TDD Section 15 check order."""
    check_date = today or date.today()

    coupon = db.session.get(Coupon, code)
    if coupon is None:
        return CouponValidationResult(valid=False, discount_inr=0.0, reason="invalid coupon")

    member_exists = db.session.execute(
        select(Member.member_id).where(Member.member_id == member_id)
    ).scalar_one_or_none()
    if member_exists is None:
        return CouponValidationResult(valid=False, discount_inr=0.0, reason="unknown member")

    # 1. Validity window (inclusive of valid_from and valid_to per R-06)
    if check_date < coupon.valid_from or check_date > coupon.valid_to:
        return CouponValidationResult(valid=False, discount_inr=0.0, reason="expired")

    # 2 & 3. Fetch global and per-customer usage counts in a single indexed pass
    total_uses, member_uses = db.session.execute(
        select(
            func.count(CouponRedemption.id),
            func.coalesce(
                func.sum(case((CouponRedemption.member_id == member_id, 1), else_=0)),
                0,
            ),
        ).where(CouponRedemption.code == code)
    ).one()
    if int(total_uses) >= coupon.max_total_uses:
        return CouponValidationResult(valid=False, discount_inr=0.0, reason="exhausted")

    if int(member_uses) >= coupon.per_customer_limit:
        return CouponValidationResult(valid=False, discount_inr=0.0, reason="limit reached")

    # 4. Stacking rule (F-05, R-05, T-05 -> 422 stacking not allowed)
    if _check_stacking_violation(coupon, other_coupons):
        raise ApiError(
            message="stacking not allowed",
            status_code=422,
            error="stacking_not_allowed",
            details={"other_coupons": ["stacking not allowed"]},
        )

    discount = calculate_coupon_discount(coupon, basket_total_inr, items)
    return CouponValidationResult(valid=True, discount_inr=float(discount), reason=None)


def redeem_coupon(
    *,
    code: str,
    member_id: str,
    txn_id: str,
    discount_inr: Decimal,
    today: date | None = None,
) -> str:
    """Record coupon usage on a transaction, enforcing limits and double-use protection."""
    check_date = today or date.today()

    try:
        coupon = db.session.execute(
            select(Coupon).where(Coupon.code == code).with_for_update()
        ).scalar_one_or_none()
        if coupon is None:
            db.session.rollback()
            raise ApiError(
                message="Coupon not found.",
                status_code=404,
                error="not_found",
                details={"code": [f"Unknown coupon '{code}'."]},
            )

        member = db.session.get(Member, member_id)
        if member is None:
            db.session.rollback()
            raise ApiError(
                message="Member not found.",
                status_code=404,
                error="not_found",
                details={"member_id": [f"Unknown member_id '{member_id}'."]},
            )

        if check_date < coupon.valid_from or check_date > coupon.valid_to:
            db.session.rollback()
            raise ApiError(
                message="Coupon is expired or not yet active.",
                status_code=409,
                error="coupon_expired",
                details={"code": ["expired"]},
            )

        existing_txn = db.session.execute(
            select(CouponRedemption).where(
                CouponRedemption.code == code,
                CouponRedemption.txn_id == txn_id,
            )
        ).scalar_one_or_none()
        if existing_txn is not None:
            db.session.rollback()
            raise ApiError(
                message="Coupon already used on this transaction.",
                status_code=409,
                error="conflict",
                details={"txn_id": ["already used on this txn"]},
            )

        total_uses = db.session.execute(
            select(func.count(CouponRedemption.id)).where(CouponRedemption.code == code)
        ).scalar_one()
        if int(total_uses) >= coupon.max_total_uses:
            db.session.rollback()
            raise ApiError(
                message="Coupon total usage limit reached.",
                status_code=409,
                error="limit_reached",
                details={"code": ["exhausted"]},
            )

        member_uses = db.session.execute(
            select(func.count(CouponRedemption.id)).where(
                CouponRedemption.code == code,
                CouponRedemption.member_id == member_id,
            )
        ).scalar_one()
        if int(member_uses) >= coupon.per_customer_limit:
            db.session.rollback()
            raise ApiError(
                message="Per-customer coupon usage limit reached.",
                status_code=409,
                error="limit_reached",
                details={"member_id": ["limit reached"]},
            )

        redemption = CouponRedemption(
            code=code,
            member_id=member_id,
            txn_id=txn_id,
            value_applied=discount_inr,
        )
        db.session.add(redemption)
        db.session.commit()
        return redemption.id
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            message="Coupon already used on this transaction or limit reached.",
            status_code=409,
            error="conflict",
        ) from exc
    except ApiError:
        raise
    except Exception:
        db.session.rollback()
        raise
