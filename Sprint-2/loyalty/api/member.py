
import hashlib
from uuid import uuid4

from flask import Blueprint, request
from sqlalchemy.exc import IntegrityError

from extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger
from loyalty.domain.redeem import (
    get_available_balance,
    get_expiring_points
)


member_bp = Blueprint("member", __name__)


# Registers a new loyalty member.
@member_bp.route("/api/v1/members", methods=["POST"])
def register_member():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "A valid JSON request body is required"}, 400

    mobile = data.get("mobile")

    if not isinstance(mobile, str) or not mobile.strip():
        return {"error": "A valid mobile number is required"}, 400

    email = data.get("email")

    if email is not None and not isinstance(email, str):
        return {"error": "Email must be a string"}, 400

    # Normalize and hash the mobile number and optional email.
    normalized_mobile = "".join(mobile.split())
    mobile_hash = hashlib.sha256(
        normalized_mobile.encode("utf-8")
    ).hexdigest()

    email_hash = None

    if email and email.strip():
        normalized_email = email.strip().lower()
        email_hash = hashlib.sha256(
            normalized_email.encode("utf-8")
        ).hexdigest()

    # Check whether the mobile number is already registered.
    existing_member = Member.query.filter_by(
        mobile_hash=mobile_hash
    ).first()

    if existing_member:
        return {"error": "Mobile number is already registered"}, 409

    member = Member(
        member_id=str(uuid4()),
        mobile_hash=mobile_hash,
        email_hash=email_hash,
        tier="Silver"
    )

    db.session.add(member)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return {"error": "Member could not be registered"}, 409

    return {
        "message": "Member registered successfully",
        "member_id": member.member_id,
        "tier": member.tier
    }, 201

#view member details
# Retrieves a member using the member ID.
@member_bp.route("/api/v1/members/<string:member_id>", methods=["GET"])
def get_member(member_id):
    member = db.session.get(Member, member_id)

    if member is None:
        return {"error": "Member not found"}, 404

    return {
        "member_id": member.member_id,
        "tier": member.tier,
        "created_at": member.created_at.isoformat()
    }, 200

#Points balance
# Retrieves the current points balance, tier and expiring points.
@member_bp.route(
    "/api/v1/loyalty/members/<string:member_id>/balance",
    methods=["GET"]
)
def get_member_points_balance(member_id):
    member = db.session.get(Member, member_id)

    if member is None:
        return {"error": "Member not found"}, 404

    balance = get_available_balance(member_id)
    expiring_30d = get_expiring_points(member_id)

    return {
        "balance": balance,
        "tier": member.tier,
        "expiring_30d": expiring_30d
    }, 200

#Earned points
# Retrieves the member's net lifetime points earned.
@member_bp.route(
    "/api/v1/loyalty/members/<string:member_id>/earned",
    methods=["GET"]
)
def get_member_earned_points(member_id):
    member = db.session.get(Member, member_id)

    if member is None:
        return {"error": "Member not found"}, 404

    # Calculate the original points earned.
    total_earned = db.session.query(
        db.func.coalesce(db.func.sum(PointsLedger.points), 0)
    ).filter_by(
        member_id=member_id,
        entry_type="earn"
    ).scalar()

    # Subtract only negative earning reversals.
    reversed_points = db.session.query(
        db.func.coalesce(db.func.sum(PointsLedger.points), 0)
    ).filter(
        PointsLedger.member_id == member_id,
        PointsLedger.entry_type == "reverse",
        PointsLedger.points < 0
    ).scalar()

    net_earned = int(total_earned) + int(reversed_points)

    return {
        "member_id": member_id,
        "total_points_earned": net_earned
    }, 200
