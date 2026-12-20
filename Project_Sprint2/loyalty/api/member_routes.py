import hashlib
import re
from uuid import uuid4
from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError
from loyalty.extensions import db
from loyalty.models import Member, PointsLedger

members_bp = Blueprint("members", __name__)

def hash_value(value): #helper function to create hash
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

@members_bp.route("/api/v1/members", methods=["POST"])
def register_member():
    """Used to create members
    Returns: {"member_id", "tier","message"}, 201 """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be valid JSON"}), 422

    mobile = data.get("mobile")
    email = data.get("email")
    #checking len of mobile number
    if not isinstance(mobile, str) or not re.fullmatch(r"\d{10}", mobile):
        return jsonify({"error": "A valid 10-digit mobile number is required"}), 422

    if email is not None:
        if not isinstance(email, str) or len(email) > 254:
            return jsonify({"error": "Invalid email address"}), 422

        email = email.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return jsonify({"error": "Invalid email address"}), 422

    mobile_hash = hash_value(mobile)
    email_hash = hash_value(email) if email else None

    existing_member = Member.query.filter_by(mobile_hash=mobile_hash).first()
    if existing_member:
        return jsonify({"error": "Member already registered"}), 409

    member = Member(member_id=str(uuid4()),mobile_hash=mobile_hash,
                    email_hash=email_hash,tier="Silver")

    try:
        db.session.add(member)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Member already registered"}), 409

    return jsonify({"member_id": member.member_id, "tier": member.tier,
        "message": "Member registered successfully"}), 201

@members_bp.route("/api/v1/members/<member_id>", methods=["GET"])
def get_member(member_id):
    member = Member.query.filter_by(member_id=member_id).first()
    if member is None:
        return jsonify({"error": "Member not found"}), 404

    return jsonify({"member_id": member.member_id, "tier": member.tier,
        "created_at": member.created_at.isoformat()}), 200

@members_bp.route("/api/v1/members/<member_id>/ledger", methods=["GET"])
def get_member_ledger(member_id):
    member = db.session.get(Member, member_id)

    if member is None:
        return jsonify({"error": "Member not found"}), 404

    ledger_entries = PointsLedger.query.filter_by(member_id=member_id
                                                ).order_by(PointsLedger.created_at.desc()).all()

    return jsonify({"member_id": member_id,
        "ledger_entries": [
            {
                "entry_id": entry.entry_id,
                "entry_type": entry.entry_type,
                "points": entry.points,
                "source_ref": entry.source_ref,
                "campaign_id": entry.campaign_id,
                "created_at": entry.created_at.isoformat(),
                "expires_at": (
                    entry.expires_at.isoformat()
                    if entry.expires_at else None
                )
            }
            for entry in ledger_entries
        ]
    }), 200