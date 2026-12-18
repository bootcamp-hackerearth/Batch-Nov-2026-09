from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import uuid
from flask import Blueprint, request, jsonify
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from loyalty.extensions import db
from loyalty.models import Member, Coupon, CouponRedemption
from loyalty.domain.coupon import (coupon_validity_reason, coupon_usage_reason, has_non_stackable_conflict)

coupons_bp = Blueprint("coupons", __name__)

#helper-function
def invalid_coupon(reason):
    return jsonify({"valid": False,"discount_inr": 0,"reason": reason}), 200

def to_decimal(value):
    if isinstance(value, bool):
        raise ValueError
    try:
        result = Decimal(str(value))
        if not result.is_finite():
            raise ValueError
        return result
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError


@coupons_bp.route("/api/v1/coupons/validate", methods=["POST"])
def validate_coupon():

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 422

    required_fields = {"code", "member_id", "basket_total_inr", "items", "other_coupons"}
    if not required_fields.issubset(data):
        return jsonify({"error": "Missing required fields"}), 422

    code = data["code"]
    member_id = data["member_id"]
    items = data["items"]
    other_coupons = data["other_coupons"]
    if (
        not isinstance(code, str) or not code.strip()
        or not isinstance(member_id, str) or not member_id.strip()
        or not isinstance(items, list) or not items
        or not isinstance(other_coupons, list)
        or any(
            not isinstance(c, str) or not c.strip()
            for c in other_coupons
        )
        or len(set(other_coupons)) != len(other_coupons)
        or code in other_coupons
    ):
        return jsonify({"error": "Invalid request fields"}), 422

    # Validate basket details
    try:
        basket_total = to_decimal(data["basket_total_inr"])
        if basket_total < 0:
            raise ValueError

        validated_items = []

        for item in items:
            if not isinstance(item, dict):
                raise ValueError

            sku_id = item.get("sku_id")
            qty = item.get("qty")
            unit_price = to_decimal(item.get("unit_price"))

            if (
                not isinstance(sku_id, str) or not sku_id.strip()
                or isinstance(qty, bool)
                or not isinstance(qty, int) or qty <= 0
                or unit_price < 0
            ):
                raise ValueError

            validated_items.append({"qty": qty,"unit_price": unit_price})

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid basket details"}), 422

    # Check member
    member = db.session.get(Member, member_id)
    if member is None:
        return invalid_coupon("member does not exist")

    # Check coupon
    coupon = db.session.get(Coupon, code)
    if coupon is None:
        return invalid_coupon("coupon does not exist")

    # Minimum basket value
    if basket_total < Decimal("100"):
        return invalid_coupon("minimum basket value is 100")

    # Check coupon validity
    today = db.session.query(func.current_date()).scalar()
    reason = coupon_validity_reason(coupon, today)
    if reason:
        return invalid_coupon(reason)

    # Check coupon usage and member usage
    reason = coupon_usage_reason(coupon, member_id)
    if reason:
        return invalid_coupon(reason)

    # Load other coupons for stacking validation
    other_coupon_records = []
    for other_code in other_coupons:
        other_coupon = db.session.get(Coupon, other_code)
        if other_coupon is None:
            return invalid_coupon("other coupon does not exist")

        other_coupon_records.append(other_coupon)

    # Check stacking
    all_coupons = [coupon] + other_coupon_records
    if has_non_stackable_conflict(all_coupons):
        return jsonify({"error": "stacking not allowed"}), 422

    # Calculate discount
    value = Decimal(str(coupon.value))
    if coupon.type == "percent_off":
        discount = (basket_total * value / Decimal("100")
        ).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )

    elif coupon.type == "fixed_off":
        discount = min(value, basket_total)

    elif coupon.type == "buy_x_get_y":
        # X = value and Y = 1 free item
        if value <= 0 or value != value.to_integral_value():
            return invalid_coupon("invalid buy_x_get_y configuration")

        buy_quantity = int(value)
        total_quantity = sum(item["qty"] for item in validated_items)

        if total_quantity < buy_quantity + 1:
            return invalid_coupon("not enough items for offer")

        cheapest_price = min(item["unit_price"] for item in validated_items)
        discount = cheapest_price

    else:
        return invalid_coupon("unsupported coupon type")

    discount = min(discount, basket_total)

    return jsonify({"valid": True, "discount_inr": float(discount),"reason": "valid"}), 200


@coupons_bp.route("/api/v1/coupons/redeem", methods=["POST"])
def redeem_coupon():

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 422

    required_fields = {"code", "member_id", "txn_id", "discount_inr"}
    if not required_fields.issubset(data):
        return jsonify({"error": "Missing required fields"}), 422

    code = data["code"]
    member_id = data["member_id"]
    txn_id = data["txn_id"]
    if (
        not isinstance(code, str) or not code.strip()
        or not isinstance(member_id, str) or not member_id.strip()
        or not isinstance(txn_id, str) or not txn_id.strip()
    ):
        return jsonify({"error": "Invalid request fields"}), 422

    # Validate discount amount
    try:
        discount = to_decimal(data["discount_inr"])
        if discount < 0:
            raise ValueError

    except (InvalidOperation, ValueError, TypeError):
        return jsonify({"error": "Invalid discount amount"}), 422

    try:
        # Lock member row
        member = Member.query.filter_by(
            member_id=member_id
        ).with_for_update().first()

        if member is None:
            db.session.rollback()
            return jsonify({"error": "Member not found"}), 404

        # Lock coupon row
        coupon = Coupon.query.filter_by(
            code=code
        ).with_for_update().first()

        if coupon is None:
            db.session.rollback()
            return jsonify({"error": "Coupon not found"}), 404

        today = db.session.query(func.current_date()).scalar()

        # Check coupon validity
        reason = coupon_validity_reason(coupon, today)

        if reason:
            db.session.rollback()
            return jsonify({"error": reason}), 409

        # Check duplicate coupon redemption on this transaction
        existing_redemption = CouponRedemption.query.filter_by(code=code,txn_id=txn_id).first()
        if existing_redemption:
            db.session.rollback()
            return jsonify({"error": "Coupon already used on this transaction"}), 409

        # Check usage limits and member-specific usage
        reason = coupon_usage_reason(coupon, member_id)
        if reason:
            db.session.rollback()
            return jsonify({"error": reason}), 409

        # Find coupons already redeemed on this transaction
        existing_coupons = db.session.query(Coupon).join(
            CouponRedemption,
            Coupon.code == CouponRedemption.code
        ).filter(
            CouponRedemption.txn_id == txn_id
        ).all()

        # Check stacking using shared function
        all_coupons = existing_coupons + [coupon]
        if has_non_stackable_conflict(all_coupons):
            db.session.rollback()
            return jsonify({"error": "Stacking not allowed"}), 409

        # Create redemption record
        redemption_id = str(uuid.uuid4())

        redemption = CouponRedemption(id=redemption_id,code=code,member_id=member_id,
                                    txn_id=txn_id,value_applied=discount)
        db.session.add(redemption)
        db.session.commit()

        return jsonify({"redemption_id": redemption_id}), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Coupon already used on this transaction"}), 409

    except Exception:
        db.session.rollback()
        raise