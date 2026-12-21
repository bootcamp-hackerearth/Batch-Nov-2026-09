"""Loyalty blueprint: points accrual (F-01) and member CRUD endpoints."""

from __future__ import annotations

from uuid import UUID

from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.domain.earn import earn_points
from app.domain.expiry import expire_points
from app.domain.ledger import compute_balance_summary, redeem_points
from app.domain.tiers import recalculate_tiers
from app.errors import ApiError
from app.extensions import db
from app.models import Member, PointsLedger
from app.schemas.loyalty import (
    EarnRequest,
    JobRunRequest,
    MemberCreateRequest,
    MemberUpdateRequest,
    RedeemRequest,
    parse_json_body,
)

loyalty_bp = Blueprint("loyalty", __name__, url_prefix="/api/v1/loyalty")


def validate_uuid_param(raw_id: str, field: str = "member_id") -> str:
    """Validate UUID path parameter and return canonical lowercase UUID string."""
    try:
        return str(UUID(raw_id))
    except ValueError as exc:
        raise ApiError(
            message="Request validation failed.",
            status_code=422,
            error="validation_error",
            details={field: [f"'{raw_id}' is not a valid UUID."]},
        ) from exc


@loyalty_bp.post("/earn")
def post_loyalty_earn():
    """Earn points for a completed transaction (idempotent on member_id + source_ref)."""
    payload = parse_json_body(request)
    req_data = EarnRequest.model_validate(payload)

    result = earn_points(
        member_id=str(req_data.member_id),
        source_ref=req_data.source_ref,
        net_amount_inr=req_data.net_amount_inr,
        campaign_id=req_data.campaign_id,
    )
    status_code = 201 if result.created else 200
    return jsonify({"points_earned": result.points_earned, "balance": result.balance}), status_code


@loyalty_bp.post("/redeem")
def post_loyalty_redeem():
    """Redeem points in FIFO order against a transaction (F-02, R-02, R-03)."""
    payload = parse_json_body(request)
    req_data = RedeemRequest.model_validate(payload)

    result = redeem_points(
        member_id=str(req_data.member_id),
        points=req_data.points,
        source_ref=req_data.source_ref,
    )
    return jsonify({"inr_value": result.inr_value, "balance": result.balance}), 201


@loyalty_bp.get("/members/<member_id>/balance")
def get_member_balance_endpoint(member_id: str):
    """Return member's current points balance, tier, and points expiring within 30 days."""
    member = db.session.get(Member, member_id)
    if member is None:
        raise ApiError(
            message="Member not found.",
            status_code=404,
            error="not_found",
            details={"member_id": [f"Unknown member_id '{member_id}'."]},
        )

    summary = compute_balance_summary(member)
    return (
        jsonify(
            {
                "balance": summary.balance,
                "tier": summary.tier,
                "expiring_30d": summary.expiring_30d,
            }
        ),
        200,
    )


@loyalty_bp.get("/members/<member_id>/history")
def get_member_history_endpoint(member_id: str):
    """Return member's current balance, tier, and chronological ledger history (FR-04)."""
    member = db.session.get(Member, member_id)
    if member is None:
        raise ApiError(
            message="Member not found.",
            status_code=404,
            error="not_found",
            details={"member_id": [f"Unknown member_id '{member_id}'."]},
        )

    summary = compute_balance_summary(member)
    entries = db.session.execute(
        select(PointsLedger)
        .where(PointsLedger.member_id == member_id)
        .order_by(PointsLedger.created_at.desc(), PointsLedger.entry_id.desc())
    ).scalars().all()
    return (
        jsonify(
            {
                "member_id": member.member_id,
                "balance": summary.balance,
                "tier": summary.tier,
                "expiring_30d": summary.expiring_30d,
                "entries": [entry.to_dict() for entry in entries],
            }
        ),
        200,
    )


@loyalty_bp.post("/members")
def create_member():
    """Create a loyalty member (accepts raw mobile/email or SHA-256 hashes)."""
    payload = parse_json_body(request)
    req_data = MemberCreateRequest.model_validate(payload)

    member = Member(
        mobile_hash=req_data.resolved_mobile_hash(),
        email_hash=req_data.resolved_email_hash(),
        tier=req_data.tier,
    )
    try:
        db.session.add(member)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            message="Member already exists.",
            status_code=409,
            error="conflict",
            details={"mobile_hash": ["A member with this mobile_hash already exists."]},
        ) from exc

    return jsonify(member.to_dict()), 201


@loyalty_bp.get("/members")
def list_members():
    """List loyalty members with limit/offset pagination."""
    limit = min(max(request.args.get("limit", default=50, type=int), 1), 200)
    offset = max(request.args.get("offset", default=0, type=int), 0)

    members = db.session.execute(
        select(Member).order_by(Member.created_at.desc()).limit(limit).offset(offset)
    ).scalars().all()
    return jsonify({"items": [m.to_dict() for m in members], "limit": limit, "offset": offset}), 200


@loyalty_bp.get("/members/<member_id>")
def get_member(member_id: str):
    """Fetch a single loyalty member profile."""
    normalized_id = validate_uuid_param(member_id)
    member = db.session.get(Member, normalized_id)
    if member is None:
        raise ApiError(
            message="Member not found.",
            status_code=404,
            error="not_found",
            details={"member_id": [f"Unknown member_id '{normalized_id}'."]},
        )
    return jsonify(member.to_dict()), 200


@loyalty_bp.put("/members/<member_id>")
def update_member(member_id: str):
    """Update mutable member attributes (email_hash, tier)."""
    normalized_id = validate_uuid_param(member_id)
    member = db.session.get(Member, normalized_id)
    if member is None:
        raise ApiError(
            message="Member not found.",
            status_code=404,
            error="not_found",
            details={"member_id": [f"Unknown member_id '{normalized_id}'."]},
        )

    payload = parse_json_body(request)
    req_data = MemberUpdateRequest.model_validate(payload)

    resolved_email = req_data.resolved_email_hash()
    if resolved_email is not None:
        member.email_hash = resolved_email
    if req_data.tier is not None:
        member.tier = req_data.tier

    db.session.commit()
    return jsonify(member.to_dict()), 200


@loyalty_bp.delete("/members/<member_id>")
def delete_member(member_id: str):
    """Delete a loyalty member when no ledger or coupon history exists."""
    normalized_id = validate_uuid_param(member_id)
    member = db.session.get(Member, normalized_id)
    if member is None:
        raise ApiError(
            message="Member not found.",
            status_code=404,
            error="not_found",
            details={"member_id": [f"Unknown member_id '{normalized_id}'."]},
        )

    try:
        db.session.delete(member)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            message="Cannot delete member with existing ledger or coupon history.",
            status_code=409,
            error="conflict",
        ) from exc

    return jsonify({"deleted": True, "member_id": normalized_id}), 200


@loyalty_bp.post("/jobs/expire")
def run_expiry_job_endpoint():
    """Run the F-07 expiry job (accepts optional as_of_date for deterministic testing)."""
    payload = parse_json_body(request) if request.data else {}
    req_data = JobRunRequest.model_validate(payload)
    result = expire_points(as_of_date=req_data.as_of_date)
    return (
        jsonify(
            {
                "as_of_date": result.as_of_date,
                "expired_entries_created": result.expired_entries_created,
                "total_points_expired": result.total_points_expired,
            }
        ),
        200,
    )


@loyalty_bp.post("/jobs/recalculate-tiers")
def run_tier_job_endpoint():
    """Run the F-03 nightly tier recalculation job."""
    payload = parse_json_body(request) if request.data else {}
    req_data = JobRunRequest.model_validate(payload)
    result = recalculate_tiers(as_of_date=req_data.as_of_date)
    return (
        jsonify(
            {
                "as_of_date": result.as_of_date,
                "members_evaluated": result.members_evaluated,
                "members_updated": result.members_updated,
            }
        ),
        200,
    )
