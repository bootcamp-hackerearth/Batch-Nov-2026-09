"""
F-04 Coupons, F-05 Stacking, F-06 Coupon validation (R-05, R-06).

Decisions made where the specification is silent or contradicts itself:
  * Rejection reasons are exactly the TDD ones: expired, exhausted,
    limit reached, stacking not allowed  (+ unknown coupon, minimum basket not met).
  * validate_coupon RETURNS {valid, discount_inr, reason}; it raises only
    for a malformed request (422).
  * Stacking: at most ONE non-stackable coupon, any number of stackable
    coupons, at most ONE points redemption, and the same coupon code can
    not be used twice on one transaction (R-05, F-05, UNIQUE(code, txn_id)).
  * buy_x_get_y value is {"buy": X, "get": Y} (or "X+Y"); the free amount is
    cheapest_unit_price x free_units, free_units = floor(units/(X+Y)) x Y (TDD).
  * Discounts are rounded to 2 decimals, half up (INR, NUMERIC(10,2)).
  * Cart items accept the API names (unit_price, qty) or (price, quantity).
"""
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from config import PERCENT_OFF_MAX, PERCENT_OFF_MIN
from domain.errors import (
    ConflictError,
    CouponRejectedError,
    InvalidInputError,
    StackingNotAllowedError,
)
from domain.utils import to_date, to_decimal
from models.coupon_redemption import CouponRedemption

COUPON_TYPES = ("percent_off", "fixed_off", "buy_x_get_y")

REASON_EXPIRED = "expired"
REASON_EXHAUSTED = "exhausted"
REASON_LIMIT = "limit reached"
REASON_STACKING = "stacking not allowed"
REASON_UNKNOWN = "unknown coupon"
REASON_MIN_BASKET = "minimum basket not met"

CENT = Decimal("0.01")


# ----------------------------------------------------------------- cart ----
def _item_price_qty(item):
    try:
        price = item["unit_price"] if "unit_price" in item else item["price"]
        qty = item["qty"] if "qty" in item else item["quantity"]
    except (KeyError, TypeError):
        raise InvalidInputError("cart item needs unit_price/price and qty/quantity")

    price = to_decimal(price, "price")
    if price < 0:
        raise InvalidInputError("item price cannot be negative")
    if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
        raise InvalidInputError("quantity must be a positive whole number")
    return price, qty


def get_subtotal(cart_items):
    return sum((p * q for p, q in map(_item_price_qty, cart_items)), Decimal("0"))


# ------------------------------------------------------------- discount ----
def parse_buy_x_get_y(value):
    """Return (buy, get) from {"buy": X, "get": Y}, "X+Y" or (X, Y)."""
    try:
        if isinstance(value, dict):
            buy, get = value.get("buy"), value.get("get")
        elif isinstance(value, str) and "+" in value:
            buy, get = (int(part) for part in value.split("+", 1))
        elif isinstance(value, (tuple, list)) and len(value) == 2:
            buy, get = value
        else:
            raise ValueError
    except ValueError:
        raise InvalidInputError("buy_x_get_y value must be {'buy': X, 'get': Y}")

    for number in (buy, get):
        if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
            raise InvalidInputError("buy and get must be positive whole numbers")
    return buy, get


def calculate_coupon_discount(coupon, cart_items):
    """F-04: discount amount in INR for one coupon on one cart."""
    subtotal = get_subtotal(cart_items)

    if coupon.type == "percent_off":
        percent = to_decimal(coupon.value, "percent")
        if not PERCENT_OFF_MIN <= percent <= PERCENT_OFF_MAX:
            raise InvalidInputError(
                f"percent_off value must be between {PERCENT_OFF_MIN} and {PERCENT_OFF_MAX}"
            )
        discount = subtotal * percent / Decimal("100")

    elif coupon.type == "fixed_off":
        fixed = to_decimal(coupon.value, "fixed discount")
        if fixed < 0:
            raise InvalidInputError("fixed discount cannot be negative")
        discount = min(fixed, subtotal)

    elif coupon.type == "buy_x_get_y":
        buy, get = parse_buy_x_get_y(coupon.value)
        units = []
        for item in cart_items:
            price, qty = _item_price_qty(item)
            units.extend([price] * qty)
        free_units = (len(units) // (buy + get)) * get
        discount = min(units) * free_units if units and free_units else Decimal("0")

    else:
        raise InvalidInputError("unsupported coupon type")

    return min(discount, subtotal).quantize(CENT, rounding=ROUND_HALF_UP)


# ------------------------------------------------------------- stacking ----
def check_stacking(coupons, points_redemptions=0):
    """Return None if the combination is allowed, otherwise the reason detail."""
    if (
        not isinstance(points_redemptions, int)
        or isinstance(points_redemptions, bool)
        or points_redemptions < 0
    ):
        raise InvalidInputError("points redemption count must be a whole number")

    codes = [coupon.code for coupon in coupons]
    if len(codes) != len(set(codes)):
        return "the same coupon cannot be used twice on one transaction"
    if points_redemptions > 1:
        return "only one points redemption per transaction"
    if sum(1 for coupon in coupons if not coupon.stackable) > 1:
        return "only one non-stackable coupon per transaction"
    return None


def validate_stacking(coupons, points_redemptions=0):
    """F-05 / R-05: raises StackingNotAllowedError (422) when violated."""
    detail = check_stacking(coupons, points_redemptions)
    if detail:
        raise StackingNotAllowedError(f"{REASON_STACKING}: {detail}")
    return True


# ------------------------------------------------------------ validity ----
def is_within_validity(coupon, today=None):
    """R-06: valid_from and valid_to are INCLUSIVE."""
    today = to_date(today) or to_date(datetime.now())
    valid_from, valid_to = to_date(coupon.valid_from), to_date(coupon.valid_to)
    if valid_from and today < valid_from:
        return False
    if valid_to and today > valid_to:
        return False
    return True


def validate_coupon_date(coupon, today=None):
    if not is_within_validity(coupon, today):
        raise CouponRejectedError(REASON_EXPIRED)
    return True


# ----------------------------------------------------------- validation ----
def _rejection(reason, detail=None):
    return {"valid": False, "discount_inr": Decimal("0.00"), "reason": reason, "detail": detail}


def validate_coupon(
    code,
    coupons,
    redemptions,
    member_id,
    cart_items,
    now=None,
    applied_coupons=None,
    minimum_basket=0,
    points_redemptions=0,
):
    """
    F-06: validate code, member, date, usage counts, minimum basket and
    stacking - in that order - and return
        {"valid": bool, "discount_inr": Decimal, "reason": str | None}
    """
    if not isinstance(code, str) or not code.strip():
        raise InvalidInputError("invalid coupon code")
    if member_id is None or not str(member_id).strip():
        raise InvalidInputError("invalid member id")

    coupon = next((c for c in coupons if c.code == code.strip()), None)
    if coupon is None:
        return _rejection(REASON_UNKNOWN)

    today = to_date(now) or to_date(datetime.now())
    if not is_within_validity(coupon, today):
        return _rejection(REASON_EXPIRED)

    coupon_uses = [r for r in redemptions if r.code == coupon.code]
    if coupon.max_total_uses is not None and len(coupon_uses) >= coupon.max_total_uses:
        return _rejection(REASON_EXHAUSTED)

    limit = 1 if coupon.per_customer_limit is None else coupon.per_customer_limit
    member_uses = [r for r in coupon_uses if str(r.member_id) == str(member_id)]
    if len(member_uses) >= limit:
        return _rejection(REASON_LIMIT)

    subtotal = get_subtotal(cart_items)
    required = max(
        to_decimal(minimum_basket, "minimum basket"),
        to_decimal(getattr(coupon, "min_basket_inr", 0) or 0, "minimum basket"),
    )
    if subtotal < required:
        return _rejection(REASON_MIN_BASKET, f"basket {subtotal} < minimum {required}")

    detail = check_stacking(list(applied_coupons or []) + [coupon], points_redemptions)
    if detail:
        return _rejection(REASON_STACKING, detail)

    return {
        "valid": True,
        "discount_inr": calculate_coupon_discount(coupon, cart_items),
        "reason": None,
        "detail": None,
    }


def record_coupon_redemption(coupon, redemptions, member_id, txn_id, discount_inr, now=None):
    """
    Build the coupon_redemption row.  409 if the coupon was already used on
    this transaction, the member limit is reached or the coupon is exhausted.
    The redemptions list is not modified.
    """
    uses = [r for r in redemptions if r.code == coupon.code]
    if any(r.txn_id == txn_id for r in uses):
        raise ConflictError("already used on this transaction")
    if coupon.max_total_uses is not None and len(uses) >= coupon.max_total_uses:
        raise ConflictError(REASON_EXHAUSTED)
    limit = 1 if coupon.per_customer_limit is None else coupon.per_customer_limit
    if sum(1 for r in uses if str(r.member_id) == str(member_id)) >= limit:
        raise ConflictError(REASON_LIMIT)

    return CouponRedemption(
        code=coupon.code,
        member_id=member_id,
        txn_id=txn_id,
        value_applied=to_decimal(discount_inr, "discount"),
        redeemed_at=now or datetime.now(),
    )