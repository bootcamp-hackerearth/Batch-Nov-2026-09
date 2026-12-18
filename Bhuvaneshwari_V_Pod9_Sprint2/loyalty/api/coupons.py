from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, request, jsonify

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from uuid import UUID,uuid4

from sqlalchemy import func, case

from loyalty.models.member import Member

from loyalty.domain.coupons import (
    calculate_discount,
    is_stacking_allowed,
    get_rejection_reason
)
from loyalty.extensions import db
from loyalty.models.coupon import Coupon
from loyalty.models.campaign import Campaign
from loyalty.models.coupon_redemption import CouponRedemption

from loyalty.api.loyalty import error_response


# Coupon Blueprint
coupons_bp = Blueprint(
    "coupons_api",
    __name__,
    url_prefix="/api/v1/coupons"
)


# Custom validation exception
class CouponValidationError(ValueError):

    def __init__(self, field, message):

        self.field = field

        super().__init__(message)


# Validate text fields
def validate_text(value, field, max_length):

    if not isinstance(value, str):

        raise CouponValidationError(
            field,
            f"{field} must be a string"
        )

    value = value.strip()

    if not value or len(value) > max_length:

        raise CouponValidationError(
            field,
            f"{field} must contain 1 to {max_length} characters"
        )

    return value


# Validate whole numbers
def validate_positive_integer(value, field):

    if (
        type(value) is not int
        or not 1 <= value <= 2147483647
    ):

        raise CouponValidationError(
            field,
            f"{field} must be a positive integer"
        )

    return value


# Validate decimal values
def validate_decimal(value, field, maximum):

    try:

        if type(value) not in (int, float, str):
            raise ValueError

        amount = Decimal(str(value))

        if not amount.is_finite():
            raise ValueError

        if amount < 0 or amount > maximum:
            raise ValueError

        rounded = amount.quantize(Decimal("0.01"))

        if amount != rounded:
            raise ValueError

        return rounded

    except (InvalidOperation, ValueError):

        raise CouponValidationError(
            field,
            f"{field} must be a valid non-negative decimal "
            f"with at most two decimal places"
        )


# Validate dates
def validate_date(value, field):

    try:

        if not isinstance(value, str):
            raise ValueError

        parsed_date = date.fromisoformat(value)

        if parsed_date.isoformat() != value:
            raise ValueError

        if parsed_date.year < 1000:
            raise ValueError

        return parsed_date

    except ValueError:

        raise CouponValidationError(
            field,
            f"{field} must use YYYY-MM-DD format"
        )


# Validate the complete coupon request
def validate_coupon_payload(data):

    if not isinstance(data, dict):

        raise CouponValidationError(
            "body",
            "Request body must be a JSON object"
        )

    coupon_type = data.get("type")

    allowed_types = (
        "percent_off",
        "fixed_off",
        "buy_x_get_y"
    )

    if coupon_type not in allowed_types:

        raise CouponValidationError(
            "type",
            "Invalid coupon type"
        )

    value = validate_decimal(
        data.get("value"),
        "value",
        Decimal("99999999.99")
    )

    # Percentage discount rule
    if coupon_type == "percent_off":

        if not Decimal("1") <= value <= Decimal("50"):

            raise CouponValidationError(
                "value",
                "Percentage discount must be between 1 and 50"
            )

    # Fixed discount rule
    if coupon_type == "fixed_off" and value <= 0:

        raise CouponValidationError(
            "value",
            "Fixed discount must be greater than zero"
        )

    valid_from = validate_date(
        data.get("valid_from"),
        "valid_from"
    )

    valid_to = validate_date(
        data.get("valid_to"),
        "valid_to"
    )

    if valid_to < valid_from:

        raise CouponValidationError(
            "valid_to",
            "End date cannot be earlier than start date"
        )

    max_total_uses = validate_positive_integer(
        data.get("max_total_uses"),
        "max_total_uses"
    )

    per_customer_limit = validate_positive_integer(
        data.get("per_customer_limit", 1),
        "per_customer_limit"
    )

    if per_customer_limit > max_total_uses:

        raise CouponValidationError(
            "per_customer_limit",
            "Customer limit cannot exceed total usage limit"
        )

    stackable = data.get("stackable", False)

    if type(stackable) is not bool:

        raise CouponValidationError(
            "stackable",
            "stackable must be true or false"
        )

    campaign_id = validate_text(
        data.get("campaign_id"),
        "campaign_id",
        100
    )

    min_basket_inr = validate_decimal(
        data.get("min_basket_inr", 0),
        "min_basket_inr",
        Decimal("9999999999.99")
    )

    buy_qty = data.get("buy_qty")
    get_qty = data.get("get_qty")

    # Buy-X-Get-Y validation
    if coupon_type == "buy_x_get_y":

        buy_qty = validate_positive_integer(
            buy_qty,
            "buy_qty"
        )

        get_qty = validate_positive_integer(
            get_qty,
            "get_qty"
        )

    elif buy_qty is not None or get_qty is not None:

        raise CouponValidationError(
            "buy_qty/get_qty",
            "Quantities apply only to buy_x_get_y coupons"
        )

    return {

        "type": coupon_type,

        "value": value,

        "valid_from": valid_from,

        "valid_to": valid_to,

        "max_total_uses": max_total_uses,

        "per_customer_limit": per_customer_limit,

        "stackable": stackable,

        "campaign_id": campaign_id,

        "min_basket_inr": min_basket_inr,

        "buy_qty": buy_qty,

        "get_qty": get_qty
    }


# Check whether a coupon has redemption history
def coupon_has_redemptions(code):

    redemption_id = db.session.execute(

        select(CouponRedemption.id)
        .where(CouponRedemption.code == code)
        .limit(1)

    ).scalar_one_or_none()

    return redemption_id is not None


# CREATE
# POST /api/v1/coupons
@coupons_bp.post("")
def create_coupon():

    data = request.get_json(silent=True)

    try:

        fields = validate_coupon_payload(data)

        code = validate_text(
            data.get("code"),
            "code",
            50
        )

    except CouponValidationError as error:

        return error_response(
            "VALIDATION_ERROR",
            str(error),
            400,
            error.field
        )

    try:

        with db.session.begin():

            existing = db.session.get(
                Coupon,
                code
            )

            if existing is not None:

                return error_response(
                    "COUPON_EXISTS",
                    "Coupon code already exists",
                    409,
                    "code"
                )

            campaign = db.session.get(
                Campaign,
                fields["campaign_id"]
            )

            if campaign is None:

                return error_response(
                    "CAMPAIGN_NOT_FOUND",
                    "Campaign does not exist",
                    404,
                    "campaign_id"
                )

            coupon = Coupon(
                code=code,
                **fields
            )

            db.session.add(coupon)

            db.session.flush()

            result = coupon.to_dict()

        return jsonify(result), 201

    except IntegrityError as error:

        db.session.rollback()

        if getattr(error.orig, "args", (None,))[0] == 1062:

            return error_response(
                "COUPON_EXISTS",
                "Coupon code already exists",
                409,
                "code"
            )

        return error_response(
            "DATABASE_CONSTRAINT_ERROR",
            "Coupon violates a database constraint",
            409
        )


# READ ALL
# GET /api/v1/coupons
@coupons_bp.get("")
def get_coupons():

    coupons = db.session.execute(

        select(Coupon)
        .order_by(Coupon.code)

    ).scalars().all()

    return jsonify({

        "count": len(coupons),

        "coupons": [
            coupon.to_dict()
            for coupon in coupons
        ]

    }), 200


# READ ONE
# GET /api/v1/coupons/<code>
@coupons_bp.get("/<code>")
def get_coupon(code):

    coupon = db.session.get(
        Coupon,
        code
    )

    if coupon is None:

        return error_response(
            "COUPON_NOT_FOUND",
            "Coupon does not exist",
            404
        )

    return jsonify(
        coupon.to_dict()
    ), 200


# UPDATE
# PUT /api/v1/coupons/<code>
@coupons_bp.put("/<code>")
def update_coupon(code):

    data = request.get_json(silent=True)

    try:

        fields = validate_coupon_payload(data)

        if "code" in data and data["code"] != code:

            raise CouponValidationError(
                "code",
                "Coupon code cannot be changed"
            )

    except CouponValidationError as error:

        return error_response(
            "VALIDATION_ERROR",
            str(error),
            400,
            error.field
        )

    try:

        with db.session.begin():

            coupon = db.session.execute(

                select(Coupon)
                .where(Coupon.code == code)
                .with_for_update()

            ).scalar_one_or_none()

            if coupon is None:

                return error_response(
                    "COUPON_NOT_FOUND",
                    "Coupon does not exist",
                    404
                )

            if coupon_has_redemptions(code):

                return error_response(
                    "COUPON_ALREADY_USED",
                    "A redeemed coupon cannot be modified",
                    409
                )

            campaign = db.session.get(
                Campaign,
                fields["campaign_id"]
            )

            if campaign is None:

                return error_response(
                    "CAMPAIGN_NOT_FOUND",
                    "Campaign does not exist",
                    404,
                    "campaign_id"
                )

            for field, value in fields.items():

                setattr(coupon, field, value)

            db.session.flush()

            result = coupon.to_dict()

        return jsonify(result), 200

    except IntegrityError:

        db.session.rollback()

        return error_response(
            "DATABASE_CONSTRAINT_ERROR",
            "Coupon update violates a database constraint",
            409
        )


# DELETE
# DELETE /api/v1/coupons/<code>
@coupons_bp.delete("/<code>")
def delete_coupon(code):

    try:

        with db.session.begin():

            coupon = db.session.execute(

                select(Coupon)
                .where(Coupon.code == code)
                .with_for_update()

            ).scalar_one_or_none()

            if coupon is None:

                return error_response(
                    "COUPON_NOT_FOUND",
                    "Coupon does not exist",
                    404
                )

            if coupon_has_redemptions(code):

                return error_response(
                    "COUPON_ALREADY_USED",
                    "Cannot delete a coupon with redemption history",
                    409
                )

            db.session.delete(coupon)

        return jsonify({

            "message": "Coupon deleted successfully",

            "code": code

        }), 200

    except IntegrityError:

        db.session.rollback()

        return error_response(
            "DATABASE_CONSTRAINT_ERROR",
            "Coupon is referenced by another database record",
            409
        )
# Standard coupon validation response
def coupon_validation_response(
    valid,
    discount=0,
    reason=None,
    status=200
):

    return jsonify({

        "valid": valid,

        "discount_inr": float(discount),

        "reason": reason

    }), status


# POST /api/v1/coupons/validate
@coupons_bp.post("/validate")
def validate_coupon():

    data = request.get_json(silent=True)

    try:

        # Validate JSON body
        if not isinstance(data, dict):

            raise CouponValidationError(
                "body",
                "Request body must be a JSON object"
            )

        # Validate coupon code
        code = validate_text(
            data.get("code"),
            "code",
            50
        )

        # Validate member UUID
        member_id = data.get("member_id")

        try:

            if not isinstance(member_id, str):
                raise ValueError

            member_id = str(UUID(member_id))

        except ValueError:

            raise CouponValidationError(
                "member_id",
                "A valid member_id is required"
            )

        # Validate basket amount
        basket_total = validate_decimal(
            data.get("basket_total_inr"),
            "basket_total_inr",
            Decimal("9999999999.99")
        )

        # Validate basket items
        raw_items = data.get("items")

        if not isinstance(raw_items, list):

            raise CouponValidationError(
                "items",
                "items must be a JSON array"
            )

        items = []

        for index, item in enumerate(raw_items):

            if not isinstance(item, dict):

                raise CouponValidationError(
                    f"items[{index}]",
                    "Each item must be a JSON object"
                )

            sku_id = validate_text(
                item.get("sku_id"),
                f"items[{index}].sku_id",
                100
            )

            qty = validate_positive_integer(
                item.get("qty"),
                f"items[{index}].qty"
            )

            unit_price = validate_decimal(
                item.get("unit_price"),
                f"items[{index}].unit_price",
                Decimal("99999999.99")
            )

            items.append({

                "sku_id": sku_id,

                "qty": qty,

                "unit_price": unit_price

            })

        # Validate other coupon codes
        other_coupons = data.get("other_coupons", [])

        if not isinstance(other_coupons, list):

            raise CouponValidationError(
                "other_coupons",
                "other_coupons must be a JSON array"
            )

        other_codes = [

            validate_text(
                other_code,
                "other_coupons",
                50
            )

            for other_code in other_coupons
        ]

    except CouponValidationError as error:

        return error_response(
            "VALIDATION_ERROR",
            str(error),
            422,
            error.field
        )

    # Check whether member exists
    member = db.session.get(
        Member,
        member_id
    )

    if member is None:

        return coupon_validation_response(
            False,
            reason="member not found"
        )

    # Retrieve primary coupon
    coupon = db.session.get(
        Coupon,
        code
    )

    if coupon is None:

        return coupon_validation_response(
            False,
            reason="coupon not found"
        )

    # Retrieve other coupons
    coupons = [coupon]

    for other_code in other_codes:

        other_coupon = db.session.get(
            Coupon,
            other_code
        )

        if other_coupon is None:

            return coupon_validation_response(
                False,
                reason="coupon not found"
            )

        coupons.append(other_coupon)

    # Verify stacking
    if not is_stacking_allowed(coupons):

        return coupon_validation_response(
            False,
            reason="stacking not allowed",
            status=422
        )

    today = date.today()

    coupon_codes = [
        selected_coupon.code
        for selected_coupon in coupons
    ]

    # Count coupon usage with SQL aggregates
    usage_rows = db.session.execute(

        select(

            CouponRedemption.code,

            func.count(CouponRedemption.id),

            func.sum(

                case(

                    (
                        CouponRedemption.member_id == member_id,
                        1
                    ),

                    else_=0

                )

            )

        )
        .where(
            CouponRedemption.code.in_(coupon_codes)
        )
        .group_by(
            CouponRedemption.code
        )

    ).all()

    # Convert query results into a dictionary
    usage = {

        used_code.casefold(): (
            total_uses,
            member_uses or 0
        )

        for used_code, total_uses, member_uses in usage_rows
    }

    # Verify eligibility of every selected coupon
    for selected_coupon in coupons:

        total_uses, member_uses = usage.get(

            selected_coupon.code.casefold(),

            (0, 0)
        )

        reason = get_rejection_reason(

            selected_coupon,

            today,

            basket_total,

            total_uses,

            member_uses,

            items
        )

        if reason is not None:

            return coupon_validation_response(
                False,
                reason=reason
            )

    # Calculate primary coupon discount
    discount = calculate_discount(

        coupon,

        basket_total,

        items
    )

    return coupon_validation_response(

        True,

        discount=discount

    )
# POST /api/v1/coupons/redeem
@coupons_bp.post("/redeem")
def redeem_coupon():

    data = request.get_json(silent=True)

    # STEP 1: Validate request input
    try:

        if not isinstance(data, dict):

            raise CouponValidationError(
                "body",
                "Request body must be a JSON object"
            )

        # Validate coupon code
        code = validate_text(
            data.get("code"),
            "code",
            50
        )

        # Validate member ID
        member_id = data.get("member_id")

        try:

            if not isinstance(member_id, str):
                raise ValueError

            member_id = str(UUID(member_id))

        except ValueError:

            raise CouponValidationError(
                "member_id",
                "A valid member_id is required"
            )

        # Validate transaction ID
        txn_id = validate_text(
            data.get("txn_id"),
            "txn_id",
            36
        )

        # Validate applied discount
        discount = validate_decimal(

            data.get("discount_inr"),

            "discount_inr",

            Decimal("99999999.99")
        )

    except CouponValidationError as error:

        return error_response(
            "VALIDATION_ERROR",
            str(error),
            422,
            error.field
        )

    today = date.today()

    try:

        # STEP 2: Start database transaction
        with db.session.begin():

            # STEP 3: Lock the member row
            member = db.session.execute(

                select(Member)
                .where(
                    Member.member_id == member_id
                )
                .with_for_update()

            ).scalar_one_or_none()

            if member is None:

                return error_response(
                    "MEMBER_NOT_FOUND",
                    "Member does not exist",
                    404
                )

            # STEP 4: Lock the coupon row
            coupon = db.session.execute(

                select(Coupon)
                .where(
                    Coupon.code == code
                )
                .with_for_update()

            ).scalar_one_or_none()

            if coupon is None:

                return error_response(
                    "COUPON_NOT_FOUND",
                    "Coupon does not exist",
                    404
                )

            # STEP 5: Retrieve previous redemptions
            # associated with this transaction
            transaction_rows = db.session.execute(

                select(CouponRedemption, Coupon)

                .join(
                    Coupon,
                    CouponRedemption.code == Coupon.code
                )

                .where(
                    CouponRedemption.txn_id == txn_id
                )

            ).all()

            existing_coupons = []

            for redemption, used_coupon in transaction_rows:

                # Transaction belongs to another member
                if redemption.member_id != member_id:

                    return error_response(
                        "TRANSACTION_CONFLICT",
                        "Transaction belongs to another member",
                        409
                    )

                # Prevent same coupon on same transaction
                if (
                    used_coupon.code.casefold()
                    == coupon.code.casefold()
                ):

                    return error_response(
                        "COUPON_ALREADY_REDEEMED",
                        "Coupon already used on this transaction",
                        409
                    )

                existing_coupons.append(used_coupon)

            # STEP 6: Check coupon stacking
            selected_coupons = existing_coupons + [coupon]

            if not is_stacking_allowed(selected_coupons):

                return error_response(
                    "STACKING_NOT_ALLOWED",
                    "stacking not allowed",
                    422
                )

            # STEP 7: Check coupon validity
            if today < coupon.valid_from:

                return error_response(
                    "COUPON_NOT_ACTIVE",
                    "Coupon is not yet active",
                    409
                )

            if today > coupon.valid_to:

                return error_response(
                    "COUPON_EXPIRED",
                    "Coupon has expired",
                    409
                )

            # STEP 8: Count total and customer usage
            total_uses, member_uses = db.session.execute(

                select(

                    func.count(CouponRedemption.id),

                    func.sum(

                        case(

                            (
                                CouponRedemption.member_id
                                == member_id,
                                1
                            ),

                            else_=0
                        )
                    )
                )

                .where(
                    CouponRedemption.code == coupon.code
                )

            ).one()

            member_uses = member_uses or 0

            # STEP 9: Check maximum total usage
            if total_uses >= coupon.max_total_uses:

                return error_response(
                    "COUPON_LIMIT_REACHED",
                    "limit reached",
                    409
                )

            # STEP 10: Check customer usage limit
            if member_uses >= coupon.per_customer_limit:

                return error_response(
                    "CUSTOMER_LIMIT_REACHED",
                    "limit reached",
                    409
                )

            # STEP 11: Verify fixed coupon amount
            if coupon.type == "fixed_off":

                if discount > coupon.value:

                    return error_response(
                        "INVALID_DISCOUNT",
                        "Discount exceeds fixed coupon value",
                        422,
                        "discount_inr"
                    )

            # STEP 12: Create redemption record
            redemption_id = str(uuid4())

            redemption = CouponRedemption(

                id=redemption_id,

                code=coupon.code,

                member_id=member_id,

                txn_id=txn_id,

                value_applied=discount
            )

            db.session.add(redemption)

            # Verify the database INSERT
            db.session.flush()

        # STEP 13: Transaction commits automatically
        return jsonify({

            "redemption_id": redemption_id

        }), 201

    except IntegrityError as error:

        # Roll back if database integrity fails
        db.session.rollback()

        error_args = getattr(
            error.orig,
            "args",
            ()
        )

        if error_args and error_args[0] == 1062:

            return error_response(
                "COUPON_ALREADY_REDEEMED",
                "Coupon already used on this transaction",
                409
            )

        return error_response(
            "DATABASE_CONSTRAINT_ERROR",
            "Coupon redemption violates a database constraint",
            409
        )