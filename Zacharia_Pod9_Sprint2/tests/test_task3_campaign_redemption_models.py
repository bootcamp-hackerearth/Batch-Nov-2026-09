"""Task 3 verification tests for Campaign and CouponRedemption models & relationships."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
import hashlib
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Campaign, Coupon, CouponRedemption, Member


def _create_campaign(campaign_id: str = "CAMP-DIWALI-26") -> Campaign:
    today = date.today()
    campaign = Campaign(
        campaign_id=campaign_id,
        budget_inr=Decimal("100000.00"),
        start_date=today,
        end_date=today + timedelta(days=30),
    )
    db.session.add(campaign)
    db.session.commit()
    return campaign


def _create_member(mobile: str = "+919876543210") -> Member:
    member = Member(mobile_hash=hashlib.sha256(mobile.encode("utf-8")).hexdigest())
    db.session.add(member)
    db.session.commit()
    return member


def test_campaign_defaults_and_constraints(app):
    campaign = _create_campaign()
    fetched = db.session.get(Campaign, "CAMP-DIWALI-26")
    assert fetched is not None
    assert fetched.alert_threshold_pct == 80

    # Negative budget violates chk_campaign_budget
    today = date.today()
    db.session.add(
        Campaign(
            campaign_id="CAMP-BAD-BUDGET",
            budget_inr=Decimal("-100.00"),
            start_date=today,
            end_date=today + timedelta(days=5),
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()

    # end_date < start_date violates chk_campaign_dates
    db.session.add(
        Campaign(
            campaign_id="CAMP-BAD-DATES",
            budget_inr=Decimal("1000.00"),
            start_date=today,
            end_date=today - timedelta(days=1),
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_coupon_campaign_fk_and_redemption_unique_constraint(app):
    campaign = _create_campaign()
    member = _create_member()
    today = date.today()

    coupon = Coupon(
        code="DIWALI15",
        type="percent_off",
        value=Decimal("15.00"),
        valid_from=today,
        valid_to=today + timedelta(days=15),
        max_total_uses=500,
        campaign_id=campaign.campaign_id,
    )
    db.session.add(coupon)
    db.session.commit()

    db.session.refresh(campaign)
    assert len(campaign.coupons) == 1
    assert campaign.coupons[0].code == "DIWALI15"

    txn_id = str(uuid4())
    redemption = CouponRedemption(
        code="DIWALI15",
        member_id=member.member_id,
        txn_id=txn_id,
        value_applied=Decimal("150.00"),
    )
    db.session.add(redemption)
    db.session.commit()

    db.session.refresh(coupon)
    db.session.refresh(member)
    assert len(coupon.redemptions) == 1
    assert len(member.coupon_redemptions) == 1

    # Same coupon on same txn violates uq_redemption_code_txn
    db.session.add(
        CouponRedemption(
            code="DIWALI15",
            member_id=member.member_id,
            txn_id=txn_id,
            value_applied=Decimal("150.00"),
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_coupon_requires_valid_campaign_fk(app):
    today = date.today()
    db.session.add(
        Coupon(
            code="ORPHAN10",
            type="fixed_off",
            value=Decimal("50.00"),
            valid_from=today,
            valid_to=today + timedelta(days=5),
            max_total_uses=10,
            campaign_id="NO-SUCH-CAMPAIGN",
        )
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
