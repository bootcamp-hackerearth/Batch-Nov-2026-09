"""Member ORM CRUD blueprint (/api/members)."""

from __future__ import annotations

from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError
from app.blueprints.helpers import error_response, require_json
from app.extensions import db
from app.models import Member

members_bp = Blueprint("members", __name__, url_prefix="/api/members")


@members_bp.get("")
@members_bp.get("/")
def list_members():
    members = db.session.execute(db.select(Member).order_by(Member.id)).scalars().all()
    return jsonify({
        "status": "ok",
        "count": len(members),
        "members": [m.to_dict() for m in members],
    }), 200


@members_bp.get("/<int:member_id>")
def get_member(member_id: int):
    member = db.session.get(Member, member_id)
    if member is None:
        return error_response(404, f"Member {member_id} not found.")
    return jsonify({"status": "ok", "member": member.to_dict()}), 200


@members_bp.post("")
@members_bp.post("/")
def create_member():
    data, err = require_json()
    if err:
        return err

    errors: dict[str, str] = {}
    full_name = data.get("full_name")
    email = data.get("email")
    membership_type = data.get("membership_type", "standard")

    if not isinstance(full_name, str) or not full_name.strip():
        errors["full_name"] = "full_name is required."
    if not isinstance(email, str) or "@" not in email or not email.strip():
        errors["email"] = "valid email is required."
    if membership_type not in {"standard", "premium", "student"}:
        errors["membership_type"] = "membership_type must be standard, premium, or student."

    if errors:
        return error_response(400, "Validation failed.", errors)

    member = Member(
        full_name=full_name.strip(),
        email=email.strip().lower(),
        membership_type=membership_type,
    )
    db.session.add(member)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response(409, "A member with that email already exists.", {"email": "Duplicate email."})

    return jsonify({"status": "ok", "member": member.to_dict()}), 201


@members_bp.put("/<int:member_id>")
def update_member(member_id: int):
    member = db.session.get(Member, member_id)
    if member is None:
        return error_response(404, f"Member {member_id} not found.")

    data, err = require_json()
    if err:
        return err

    if "full_name" in data:
        if not isinstance(data["full_name"], str) or not data["full_name"].strip():
            return error_response(400, "Validation failed.", {"full_name": "Must be non-empty."})
        member.full_name = data["full_name"].strip()
    if "membership_type" in data:
        if data["membership_type"] not in {"standard", "premium", "student"}:
            return error_response(400, "Validation failed.", {"membership_type": "Invalid type."})
        member.membership_type = data["membership_type"]

    db.session.commit()
    return jsonify({"status": "ok", "member": member.to_dict()}), 200


@members_bp.delete("/<int:member_id>")
def delete_member(member_id: int):
    member = db.session.get(Member, member_id)
    if member is None:
        return error_response(404, f"Member {member_id} not found.")
    db.session.delete(member)
    db.session.commit()
    return jsonify({"status": "ok", "deleted_id": member_id}), 200
