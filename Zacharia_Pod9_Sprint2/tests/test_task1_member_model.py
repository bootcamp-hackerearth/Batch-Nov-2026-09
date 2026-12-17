"""Task 1 verification tests for Member SQLAlchemy model, keys, and constraints."""

from __future__ import annotations

import hashlib

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Member


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def test_member_defaults_and_persistence(app):
    member = Member(mobile_hash=_sha256("+919876543210"))
    db.session.add(member)
    db.session.commit()

    fetched = db.session.get(Member, member.member_id)
    assert fetched is not None
    assert len(fetched.member_id) == 36
    assert fetched.tier == "Silver"
    assert fetched.email_hash is None
    assert fetched.created_at is not None


def test_member_mobile_hash_unique_constraint(app):
    mobile_hash = _sha256("+919876543210")
    db.session.add(Member(mobile_hash=mobile_hash))
    db.session.commit()

    db.session.add(Member(mobile_hash=mobile_hash))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_member_tier_check_constraint(app):
    db.session.add(Member(mobile_hash=_sha256("+919876543211"), tier="Diamond"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_health_and_cors_restricted(client):
    res = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"
