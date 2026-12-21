"""Task 2 verification tests for PointsLedger and Coupon SQLAlchemy models."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
import hashlib

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Campaign, Coupon, Member, PointsLedger


def _create_member(mobile: str = "+919876543210") -> Member:
    member = Member(mobile_hash=hashlib.sha256(mobile.encode("utf-8")).hexdigest())
    db.session.add(member)
    db.session.commit()
    return member


def test_points_ledger_earn_redeem_and_relationship(app):
    member = _create_member()
    today = date.today()

    earn = PointsLedger(
        member_id=member.member_id,
        entry_type="earn",
        points=120,
        source_ref="TXN-1001",
        expires_at=today + timedelta(days=365),
    )
    redeem = PointsLedger(
        member_id=member.member_id,
        entry_type="redeem",
        points=-50,
        source_ref="RED-1001",
    )
    db.session.add_all([earn, redeem])
    db.session.commit()

    db.session.refresh(member)
    assert len(member.ledger_entries) == 2
    assert sum(entry.points for entry in member.ledger_entries) == 70


def test_points_ledger_idempotency_unique_constraint(app):
    member = _create_member()
    exp = date.today() + timedelta(days=365)

    db.session.add(
        PointsLedger(
            member_id=member.member_id,
            entry_type="earn",
            points=12,
            source_ref="TXN-DUP",
            expires_at=exp,
        )
    )
    db.session.commit()

    db.session.add(
        PointsLedger(
            member_id=member.member_id,
            entry_type="earn",
            points=12,
            source_ref="TXN-DUP",
            expires_at=exp,
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_points_ledger_sign_and_expiry_constraints(app):
    member = _create_member()

    # Earn without expires_at violates chk_ledger_expires_at
    db.session.add(
        PointsLedger(
            member_id=member.member_id,
            entry_type="earn",
            points=10,
            source_ref="TXN-NO-EXP",
            expires_at=None,
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()

    # Redeem with positive points violates chk_ledger_points_sign
    db.session.add(
        PointsLedger(
            member_id=member.member_id,
            entry_type="redeem",
            points=50,
            source_ref="RED-POS",
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_points_ledger_fk_requires_existing_member(app):
    db.session.add(
        PointsLedger(
            member_id="00000000-0000-0000-0000-000000000000",
            entry_type="earn",
            points=10,
            source_ref="TXN-GHOST",
            expires_at=date.today() + timedelta(days=365),
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_coupon_defaults_and_constraints(app):
    today = date.today()
    db.session.add(
        Campaign(
            campaign_id="CAMP-01",
            budget_inr=Decimal("100000.00"),
            start_date=today,
            end_date=today + timedelta(days=30),
        )
    )
    db.session.commit()

    coupon = Coupon(
        code="SAVE20",
        type="percent_off",
        value=Decimal("20.00"),
        valid_from=today,
        valid_to=today + timedelta(days=30),
        max_total_uses=100,
        campaign_id="CAMP-01",
    )
    db.session.add(coupon)
    db.session.commit()

    fetched = db.session.get(Coupon, "SAVE20")
    assert fetched is not None
    assert fetched.per_customer_limit == 1
    assert fetched.stackable is False

    # percent_off > 50 violates chk_coupon_value
    db.session.add(
        Coupon(
            code="SAVE60",
            type="percent_off",
            value=Decimal("60.00"),
            valid_from=today,
            valid_to=today + timedelta(days=10),
            max_total_uses=10,
            campaign_id="CAMP-01",
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()

    # valid_to < valid_from violates chk_coupon_dates
    db.session.add(
        Coupon(
            code="BADDATE",
            type="fixed_off",
            value=Decimal("50.00"),
            valid_from=today,
            valid_to=today - timedelta(days=1),
            max_total_uses=10,
            campaign_id="CAMP-01",
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
