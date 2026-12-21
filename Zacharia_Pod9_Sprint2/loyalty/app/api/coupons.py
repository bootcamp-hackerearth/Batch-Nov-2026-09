"""Coupons blueprint: validation (F-06), redemption (F-04/F-05), and coupon CRUD."""

from __future__ import annotations

from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.domain.coupons import redeem_coupon, validate_coupon
from app.errors import ApiError
from app.extensions import db
from app.models import Campaign, Coupon
from app.schemas.coupons import (
    CouponCreateRequest,
    CouponRedeemRequest,
    CouponUpdateRequest,
    CouponValidateRequest,
)
from app.schemas.loyalty import parse_json_body

coupons_bp = Blueprint("coupons", __name__, url_prefix="/api/v1/coupons")


@coupons_bp.post("/validate")
def post_coupons_validate():
    """Validate a coupon for a basket and return discount_inr or rejection reason."""
    payload = parse_json_body(request)
    req_data = CouponValidateRequest.model_validate(payload)

    result = validate_coupon(
        code=req_data.code,
        member_id=str(req_data.member_id),
        basket_total_inr=req_data.basket_total_inr,
        items=req_data.items,
        other_coupons=req_data.other_coupons,
    )
    return (
        jsonify(
            {
                "valid": result.valid,
                "discount_inr": result.discount_inr,
                "reason": result.reason,
            }
        ),
        200,
    )


@coupons_bp.post("/redeem")
def post_coupons_redeem():
    """Record coupon redemption on a transaction."""
    payload = parse_json_body(request)
    req_data = CouponRedeemRequest.model_validate(payload)

    redemption_id = redeem_coupon(
        code=req_data.code,
        member_id=str(req_data.member_id),
        txn_id=str(req_data.txn_id),
        discount_inr=req_data.discount_inr,
    )
    return jsonify({"redemption_id": redemption_id}), 201


@coupons_bp.post("")
def create_coupon():
    """Create a new coupon definition linked to an existing campaign."""
    payload = parse_json_body(request)
    req_data = CouponCreateRequest.model_validate(payload)

    if db.session.get(Campaign, req_data.campaign_id) is None:
        raise ApiError(
            message="Campaign not found.",
            status_code=404,
            error="not_found",
            details={"campaign_id": [f"Unknown campaign_id '{req_data.campaign_id}'."]},
        )

    coupon = Coupon(
        code=req_data.code,
        type=req_data.type,
        value=req_data.value,
        valid_from=req_data.valid_from,
        valid_to=req_data.valid_to,
        max_total_uses=req_data.max_total_uses,
        per_customer_limit=req_data.per_customer_limit,
        stackable=req_data.stackable,
        campaign_id=req_data.campaign_id,
    )
    try:
        db.session.add(coupon)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            message="Coupon code already exists.",
            status_code=409,
            error="conflict",
            details={"code": [f"Coupon '{req_data.code}' already exists."]},
        ) from exc

    return jsonify(coupon.to_dict()), 201


@coupons_bp.get("")
def list_coupons():
    """List coupon definitions with optional campaign_id filter."""
    campaign_id = request.args.get("campaign_id")
    stmt = select(Coupon).order_by(Coupon.code.asc())
    if campaign_id:
        stmt = stmt.where(Coupon.campaign_id == campaign_id)
    coupons = db.session.execute(stmt).scalars().all()
    return jsonify({"items": [c.to_dict() for c in coupons]}), 200


@coupons_bp.get("/<code>")
def get_coupon(code: str):
    """Fetch a single coupon definition."""
    coupon = db.session.get(Coupon, code)
    if coupon is None:
        raise ApiError(
            message="Coupon not found.",
            status_code=404,
            error="not_found",
            details={"code": [f"Unknown coupon '{code}'."]},
        )
    return jsonify(coupon.to_dict()), 200


@coupons_bp.put("/<code>")
def update_coupon(code: str):
    """Update mutable coupon settings."""
    coupon = db.session.get(Coupon, code)
    if coupon is None:
        raise ApiError(
            message="Coupon not found.",
            status_code=404,
            error="not_found",
            details={"code": [f"Unknown coupon '{code}'."]},
        )

    payload = parse_json_body(request)
    req_data = CouponUpdateRequest.model_validate(payload)

    new_valid_from = req_data.valid_from if req_data.valid_from is not None else coupon.valid_from
    new_valid_to = req_data.valid_to if req_data.valid_to is not None else coupon.valid_to
    if new_valid_to < new_valid_from:
        raise ApiError(
            message="Request validation failed.",
            status_code=422,
            error="validation_error",
            details={"valid_to": ["valid_to must be on or after valid_from."]},
        )
    if req_data.value is not None:
        if coupon.type == "percent_off" and (req_data.value < 1 or req_data.value > 50):
            raise ApiError(
                message="Request validation failed.",
                status_code=422,
                error="validation_error",
                details={"value": ["percent_off value must be between 1 and 50."]},
            )
        coupon.value = req_data.value

    coupon.valid_from = new_valid_from
    coupon.valid_to = new_valid_to
    if req_data.max_total_uses is not None:
        coupon.max_total_uses = req_data.max_total_uses
    if req_data.per_customer_limit is not None:
        coupon.per_customer_limit = req_data.per_customer_limit
    if req_data.stackable is not None:
        coupon.stackable = req_data.stackable

    db.session.commit()
    return jsonify(coupon.to_dict()), 200


@coupons_bp.delete("/<code>")
def delete_coupon(code: str):
    """Delete an unused coupon definition."""
    coupon = db.session.get(Coupon, code)
    if coupon is None:
        raise ApiError(
            message="Coupon not found.",
            status_code=404,
            error="not_found",
            details={"code": [f"Unknown coupon '{code}'."]},
        )

    try:
        db.session.delete(coupon)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            message="Cannot delete coupon with existing redemptions.",
            status_code=409,
            error="conflict",
        ) from exc

    return jsonify({"deleted": True, "code": code}), 200
