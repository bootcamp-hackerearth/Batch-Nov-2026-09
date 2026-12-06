"""F-04, F-05, F-06: Coupon types, status state machine, validation, and redemption."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal, Mapping, Optional, Sequence
from uuid import UUID

from domain.models import Coupon, CouponRedemption

CouponStatus = Literal["draft", "active", "exhausted", "expired"]

MIN_BASKET_INR: dict[str, Decimal] = {
    "percent_off": Decimal("500"),
    "fixed_off": Decimal("500"),
}


class CouponRedemptionError(Exception):
    """Raised when coupon redemption violates limits or UNIQUE(code, txn_id) (409)."""


class StackingError(ValueError):
    """Raised when F-05 / R-05 stacking rules are violated (422)."""


@dataclass(frozen=True)
class BasketItem:
    """Line item in a basket for coupon validation."""

    sku_id: str
    qty: int
    unit_price: Decimal


@dataclass(frozen=True)
class CouponValidationResult:
    """Result of pure coupon validation (TDD Section 14/15)."""

    valid: bool
    discount_inr: Decimal
    reason: Optional[str] = None


def get_coupon_status(
    coupon: Coupon,
    redemptions: Sequence[CouponRedemption] = (),
    today: Optional[date] = None,
) -> CouponStatus:
    """TDD Section 16 state machine: draft -> active -> exhausted | expired."""
    check_date = today or datetime.now(timezone.utc).date()
    if check_date < coupon.valid_from:
        return "draft"
    if check_date > coupon.valid_to:
        return "expired"
    total_uses = sum(1 for r in redemptions if r.code == coupon.code)
    if total_uses >= coupon.max_total_uses:
        return "exhausted"
    return "active"


def calculate_coupon_discount(
    coupon: Coupon,
    basket_total_inr: Decimal,
    items: Sequence[BasketItem] = (),
    buy_x: Optional[int] = None,
    get_y: int = 1,
) -> Decimal:
    """F-04: Compute discount for percent_off (1..50), fixed_off, or buy_x_get_y."""
    zero = Decimal("0.00")
    if basket_total_inr <= 0:
        return zero

    if coupon.type == "percent_off":
        return (basket_total_inr * coupon.value / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    if coupon.type == "fixed_off":
        return min(coupon.value, basket_total_inr).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    if coupon.type == "buy_x_get_y":
        prices = sorted(
            item.unit_price
            for item in items
            if item.qty > 0
            for _ in range(item.qty)
        )
        if not prices:
            return zero
        x_units = buy_x if buy_x is not None else int(coupon.value)
        group_size = x_units + get_y
        free_units = (len(prices) // group_size) * get_y if group_size > 0 else 0
        discount = sum(prices[:free_units], Decimal("0"))
        return min(discount, basket_total_inr).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    return zero


def validate_coupon_stacking(
    coupon: Coupon,
    other_coupons: Sequence[Coupon] = (),
) -> bool:
    """F-05 / R-05: At most one non-stackable coupon per transaction; no duplicate codes."""
    if any(c.code == coupon.code for c in other_coupons):
        return False
    if not coupon.stackable and any(not c.stackable for c in other_coupons):
        return False
    return True


def validate_transaction_stacking(
    coupons: Sequence[Coupon] = (),
    points_redemption_count: int = 0,
) -> None:
    """F-05 / R-05: Validate full transaction offer stacking (coupons + points redemption)."""
    if points_redemption_count > 1:
        raise StackingError("at most one points redemption per transaction")
    codes = [c.code for c in coupons]
    if len(codes) != len(set(codes)):
        raise StackingError("stacking not allowed")
    non_stackable_count = sum(1 for c in coupons if not c.stackable)
    if non_stackable_count > 1:
        raise StackingError("stacking not allowed")


def validate_coupon(
    coupon: Coupon,
    member_id: UUID,
    basket_total_inr: Decimal,
    items: Sequence[BasketItem] = (),
    other_coupons: Sequence[Coupon] = (),
    redemptions: Sequence[CouponRedemption] = (),
    today: Optional[date] = None,
    min_basket_inr: Optional[Decimal] = None,
    buy_x: Optional[int] = None,
    get_y: int = 1,
) -> CouponValidationResult:
    """Pure implementation of TDD Section 15: Coupon validation (F-06)."""
    check_date = today or datetime.now(timezone.utc).date()

    # Step 1: Date validity (R-06: inclusive of valid_from and valid_to)
    if check_date < coupon.valid_from or check_date > coupon.valid_to:
        return CouponValidationResult(valid=False, discount_inr=Decimal("0.00"), reason="expired")

    # Step 2: Total usage limit
    coupon_redemptions = [r for r in redemptions if r.code == coupon.code]
    if len(coupon_redemptions) >= coupon.max_total_uses:
        return CouponValidationResult(valid=False, discount_inr=Decimal("0.00"), reason="exhausted")

    # Step 3: Per-customer usage limit
    member_uses = sum(1 for r in coupon_redemptions if r.member_id == member_id)
    if member_uses >= coupon.per_customer_limit:
        return CouponValidationResult(valid=False, discount_inr=Decimal("0.00"), reason="limit reached")

    # Minimum basket check (F-06)
    required_min_basket = (
        min_basket_inr
        if min_basket_inr is not None
        else MIN_BASKET_INR.get(coupon.type, Decimal("0"))
    )
    if basket_total_inr < required_min_basket:
        return CouponValidationResult(valid=False, discount_inr=Decimal("0.00"), reason="minimum basket not met")

    # Step 4: Stacking rule (R-05 / F-05)
    if not validate_coupon_stacking(coupon, other_coupons):
        return CouponValidationResult(valid=False, discount_inr=Decimal("0.00"), reason="stacking not allowed")

    discount = calculate_coupon_discount(
        coupon, basket_total_inr, items=items, buy_x=buy_x, get_y=get_y
    )
    return CouponValidationResult(valid=True, discount_inr=discount, reason=None)


def redeem_coupon(
    coupon: Coupon,
    member_id: UUID,
    txn_id: UUID,
    discount_inr: Decimal,
    redemptions: Sequence[CouponRedemption] = (),
    today: Optional[date] = None,
    other_coupons_on_txn: Sequence[Coupon] = (),
    coupons_by_code: Optional[Mapping[str, Coupon]] = None,
) -> CouponRedemption:
    """F-04 / R-05 / TDD Section 14: Record coupon use on a transaction."""
    check_date = today or datetime.now(timezone.utc).date()
    if check_date < coupon.valid_from or check_date > coupon.valid_to:
        raise CouponRedemptionError("coupon expired or not active")

    coupon_redemptions = [r for r in redemptions if r.code == coupon.code]
    if any(r.txn_id == txn_id for r in coupon_redemptions):
        raise CouponRedemptionError("already used on this txn")
    if len(coupon_redemptions) >= coupon.max_total_uses:
        raise CouponRedemptionError("exhausted")
    if sum(1 for r in coupon_redemptions if r.member_id == member_id) >= coupon.per_customer_limit:
        raise CouponRedemptionError("limit reached")

    txn_coupons = list(other_coupons_on_txn)
    if coupons_by_code:
        txn_coupons.extend(
            coupons_by_code[r.code]
            for r in redemptions
            if r.txn_id == txn_id and r.code in coupons_by_code and r.code != coupon.code
        )
    if not validate_coupon_stacking(coupon, txn_coupons):
        raise StackingError("stacking not allowed")

    return CouponRedemption(
        code=coupon.code,
        member_id=member_id,
        txn_id=txn_id,
        value_applied=discount_inr,
    )
