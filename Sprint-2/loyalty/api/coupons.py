
from uuid import uuid4
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Blueprint, request
from sqlalchemy.exc import IntegrityError

from extensions import db
from loyalty.models.member import Member
from loyalty.models.coupon import Coupon
from loyalty.models.coupon_redemption import CouponRedemption


# Blueprint for the Coupon API.
coupon_bp = Blueprint("coupons", __name__)


# Converts a value into a valid decimal amount.
def get_decimal(value):
    if isinstance(value, bool):
        raise InvalidOperation

    amount = Decimal(str(value))

    if not amount.is_finite():
        raise InvalidOperation

    return amount


# Calculates the discount for a Buy X Get Y coupon.
def calculate_buy_x_get_y_discount(coupon, items):
    buy_quantity = coupon.buy_quantity
    free_quantity = int(coupon.value)

    if (
        buy_quantity is None
        or buy_quantity <= 0
        or coupon.value != free_quantity
        or free_quantity <= 0
    ):
        raise ValueError("Invalid Buy X Get Y coupon configuration")

    total_quantity = sum(item["qty"] for item in items)

    free_units = (
        total_quantity // (buy_quantity + free_quantity)
    ) * free_quantity

    if free_units == 0:
        return Decimal("0.00")

    # Finds the cheapest items first.
    sorted_items = sorted(
        items,
        key=lambda item: item["unit_price"]
    )

    discount = Decimal("0.00")
    remaining_free = free_units

    for item in sorted_items:
        free_items = min(item["qty"], remaining_free)

        discount += item["unit_price"] * free_items
        remaining_free -= free_items

        if remaining_free == 0:
            break

    return discount


# Validates a coupon and calculates its discount.
@coupon_bp.route(
    "/api/v1/coupons/validate",
    methods=["POST"]
)
def validate_coupon():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "A valid JSON request body is required"}, 422

    code = data.get("code")
    member_id = data.get("member_id")
    basket_total = data.get("basket_total_inr")
    items = data.get("items")
    other_coupons = data.get("other_coupons", [])

    # Validate required fields.
    if not isinstance(code, str) or not code.strip():
        return {"error": "A valid coupon code is required"}, 422

    if not isinstance(member_id, str) or not member_id.strip():
        return {"error": "A valid member_id is required"}, 422

    if isinstance(basket_total, bool) or not isinstance(
        basket_total, (int, float)
    ):
        return {"error": "basket_total_inr must be a number"}, 422

    try:
        basket_amount = get_decimal(basket_total)
    except (InvalidOperation, ValueError):
        return {"error": "Invalid basket amount"}, 422

    if basket_amount < 0:
        return {"error": "Basket amount cannot be negative"}, 422

    if not isinstance(items, list) or not items:
        return {"error": "A valid items list is required"}, 422

    if not isinstance(other_coupons, list):
        return {"error": "other_coupons must be a list"}, 422

    # Validate each basket item.
    validated_items = []

    for item in items:
        if not isinstance(item, dict):
            return {"error": "Each item must be a JSON object"}, 422

        sku_id = item.get("sku_id")
        qty = item.get("qty")
        unit_price = item.get("unit_price")

        if not isinstance(sku_id, str) or not sku_id.strip():
            return {"error": "Each item requires a valid sku_id"}, 422

        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            return {"error": "Item quantity must be a positive integer"}, 422

        if isinstance(unit_price, bool) or not isinstance(
            unit_price, (int, float)
        ):
            return {"error": "Item unit_price must be a number"}, 422

        try:
            price = get_decimal(unit_price)
        except (InvalidOperation, ValueError):
            return {"error": "Invalid item price"}, 422

        if price < 0:
            return {"error": "Item price cannot be negative"}, 422

        validated_items.append({
            "sku_id": sku_id,
            "qty": qty,
            "unit_price": price
        })

    # Validate other coupon codes.
    if any(
        not isinstance(other_code, str) or not other_code.strip()
        for other_code in other_coupons
    ):
        return {
            "error": "other_coupons must contain valid coupon codes"
        }, 422

    other_coupon_codes = [
        other_code.strip() for other_code in other_coupons
    ]

    # Check for duplicate coupon codes.
    if len(other_coupon_codes) != len(set(other_coupon_codes)):
        return {
            "valid": False,
            "reason": "duplicate coupon codes"
        }, 422

    # The current coupon cannot also appear in other_coupons.
    if code.strip() in other_coupon_codes:
        return {
            "valid": False,
            "reason": "duplicate coupon codes"
        }, 422

    # Check whether the member exists.
    member = Member.query.filter_by(
        member_id=member_id
    ).first()

    if member is None:
        return {"valid": False, "reason": "member not found"}, 404

    # Find the requested coupon.
    coupon = Coupon.query.filter_by(
        code=code.strip()
    ).first()

    if coupon is None:
        return {"valid": False, "reason": "invalid coupon"}, 200

    # Check coupon validity dates. Both dates are inclusive.
    today = date.today()

    if today < coupon.valid_from or today > coupon.valid_to:
        return {"valid": False, "reason": "expired"}, 200

    # Check total coupon usage.
    total_uses = CouponRedemption.query.filter_by(
        code=coupon.code
    ).count()

    if total_uses >= coupon.max_total_uses:
        return {"valid": False, "reason": "exhausted"}, 200

    # Check the member's coupon usage.
    member_uses = CouponRedemption.query.filter_by(
        code=coupon.code,
        member_id=member_id
    ).count()

    if member_uses >= coupon.per_customer_limit:
        return {"valid": False, "reason": "limit reached"}, 200

    # Check the minimum basket requirement.
    if (
        coupon.min_basket_inr is not None
        and basket_amount < coupon.min_basket_inr
    ):
        return {
            "valid": False,
            "reason": "minimum basket amount not met"
        }, 200

    # Check the stacking rules.
    existing_coupons = []

    if other_coupon_codes:
        existing_coupons = Coupon.query.filter(
            Coupon.code.in_(other_coupon_codes)
        ).all()

        if len(existing_coupons) != len(other_coupon_codes):
            return {
                "valid": False,
                "reason": "invalid other coupon"
            }, 200

    # Include the current coupon when checking stacking.
    transaction_coupons = [coupon] + existing_coupons

    non_stackable_count = sum(
        1 for item in transaction_coupons
        if not item.stackable
    )

    if non_stackable_count > 1:
        return {
            "valid": False,
            "reason": "stacking not allowed"
        }, 422

    # Calculate the discount based on the coupon type.
    try:
        if coupon.type == "percent_off":
            if not Decimal("1") <= coupon.value <= Decimal("50"):
                return {
                    "valid": False,
                    "reason": "invalid percentage value"
                }, 200

            discount = (
                basket_amount * coupon.value / Decimal("100")
            )

        elif coupon.type == "fixed_off":
            discount = min(coupon.value, basket_amount)

        elif coupon.type == "buy_x_get_y":
            discount = calculate_buy_x_get_y_discount(
                coupon,
                validated_items
            )

        else:
            return {
                "valid": False,
                "reason": "unsupported coupon type"
            }, 200

    except (ValueError, InvalidOperation):
        return {
            "valid": False,
            "reason": "invalid coupon configuration"
        }, 200

    # The discount cannot exceed the basket amount.
    discount = min(discount, basket_amount)

    discount = discount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return {
        "valid": True,
        "discount_inr": float(discount),
        "reason": "Coupon applied successfully"
    }, 200


# Records a coupon redemption.
@coupon_bp.route(
    "/api/v1/coupons/redeem",
    methods=["POST"]
)
def redeem_coupon():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "A valid JSON request body is required"}, 422

    code = data.get("code")
    member_id = data.get("member_id")
    txn_id = data.get("txn_id")
    discount_value = data.get("discount_inr")

    # Validate required fields.
    if not isinstance(code, str) or not code.strip():
        return {"error": "A valid coupon code is required"}, 422

    if not isinstance(member_id, str) or not member_id.strip():
        return {"error": "A valid member_id is required"}, 422

    if not isinstance(txn_id, str) or not txn_id.strip():
        return {"error": "A valid txn_id is required"}, 422

    try:
        discount = get_decimal(discount_value)
    except (InvalidOperation, ValueError, TypeError):
        return {"error": "A valid discount_inr amount is required"}, 422

    if discount <= 0:
        return {"error": "Discount must be greater than zero"}, 422

    # Lock the member row to serialize redemptions by this member.
    member = Member.query.filter_by(
        member_id=member_id
    ).with_for_update().first()

    if member is None:
        return {"error": "Member not found"}, 404

    # Lock the coupon row while checking usage limits.
    coupon = Coupon.query.filter_by(
        code=code.strip()
    ).with_for_update().first()

    if coupon is None:
        return {"error": "Invalid coupon"}, 404

    # Check coupon validity dates.
    today = date.today()

    if today < coupon.valid_from or today > coupon.valid_to:
        return {"error": "Coupon has expired or is not yet valid"}, 409

    # Check whether this coupon was already redeemed
    # for the same transaction.
    existing_redemption = CouponRedemption.query.filter_by(
        code=coupon.code,
        txn_id=txn_id
    ).first()

    if existing_redemption is not None:
        return {
            "error": "Coupon already redeemed for this transaction"
        }, 409

    # Check total coupon usage.
    total_uses = CouponRedemption.query.filter_by(
        code=coupon.code
    ).count()

    if total_uses >= coupon.max_total_uses:
        return {"error": "Coupon usage limit exhausted"}, 409

    # Check per-customer usage limit.
    member_uses = CouponRedemption.query.filter_by(
        code=coupon.code,
        member_id=member_id
    ).count()

    if member_uses >= coupon.per_customer_limit:
        return {"error": "Customer coupon usage limit reached"}, 409

    # Find other coupons already redeemed for this transaction.
    transaction_redemptions = CouponRedemption.query.filter_by(
        txn_id=txn_id
    ).all()

    # All coupons in one transaction must belong to the same member.
    if any(
        redemption.member_id != member_id
        for redemption in transaction_redemptions
    ):
        return {
            "error": "Transaction member does not match"
        }, 409

    # Retrieve the coupon definitions for existing redemptions.
    existing_codes = [
        redemption.code for redemption in transaction_redemptions
    ]

    existing_coupons = []

    if existing_codes:
        existing_coupons = Coupon.query.filter(
            Coupon.code.in_(existing_codes)
        ).all()

    # Check that all existing coupon definitions were found.
    if len(existing_coupons) != len(set(existing_codes)):
        return {
            "error": "Invalid existing coupon redemption"
        }, 409

    # Include the current coupon when checking stacking.
    transaction_coupons = existing_coupons + [coupon]

    non_stackable_count = sum(
        1 for item in transaction_coupons
        if not item.stackable
    )

    if non_stackable_count > 1:
        return {
            "error": "stacking not allowed"
        }, 422

    # Create the redemption record.
    redemption = CouponRedemption(
        id=str(uuid4()),
        code=coupon.code,
        member_id=member_id,
        txn_id=txn_id,
        value_applied=discount
    )

    db.session.add(redemption)

    try:
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return {
            "error": "Coupon already redeemed for this transaction"
        }, 409

    return {
        "redemption_id": redemption.id
    }, 201
