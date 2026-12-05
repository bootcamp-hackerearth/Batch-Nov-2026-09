from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

import config
from domain.models import Campaign, Coupon, CouponRedemption, Member, PointsLedger


def test_config_defaults():
    assert config.DATABASE_URL.startswith("postgresql://")
    assert config.POINTS_PER_100_INR == 1
    assert config.POINT_VALUE_INR == 0.25
    assert config.MIN_REDEEM_POINTS == 200
    assert config.EXPIRY_DAYS == 365
    assert config.GOLD_THRESHOLD == 5000
    assert config.PLATINUM_THRESHOLD == 20000
    assert config.ALERT_THRESHOLD_PCT == 80


def test_member_model_defaults_and_validation():
    m = Member(mobile_hash="abc123")
    assert m.tier == "Silver"
    assert m.email_hash is None
    with pytest.raises(ValidationError):
        Member(mobile_hash="")
    with pytest.raises(ValidationError):
        Member(mobile_hash="abc123", tier="Diamond")


def test_points_ledger_rules_and_immutability():
    m_id = uuid4()
    earn = PointsLedger(
        member_id=m_id,
        entry_type="earn",
        points=50,
        source_ref="txn-1",
        expires_at=date.today() + timedelta(days=365),
    )
    assert earn.points == 50
    with pytest.raises(ValidationError):
        earn.points = 100  # frozen / append-only

    with pytest.raises(ValidationError):
        PointsLedger(member_id=m_id, entry_type="earn", points=0, source_ref="txn-1", expires_at=date.today())
    with pytest.raises(ValidationError):
        PointsLedger(member_id=m_id, entry_type="earn", points=10, source_ref="txn-1")
    with pytest.raises(ValidationError):
        PointsLedger(member_id=m_id, entry_type="redeem", points=200, source_ref="r-1")
    with pytest.raises(ValidationError):
        PointsLedger(
            member_id=m_id,
            entry_type="expire",
            points=-10,
            source_ref="e-1",
            expires_at=date.today(),
        )
    rev = PointsLedger(member_id=m_id, entry_type="reverse", points=50, source_ref="r-1")
    assert rev.expires_at is None


def test_coupon_coupon_redemption_and_campaign_models():
    c = Coupon(
        code="SAVE10",
        type="percent_off",
        value=Decimal("10"),
        valid_from=date(2026, 11, 1),
        valid_to=date(2026, 11, 30),
        max_total_uses=10,
        campaign_id="CAMP-1",
    )
    assert c.per_customer_limit == 1
    assert c.stackable is False

    with pytest.raises(ValidationError):
        Coupon(
            code="BAD",
            type="percent_off",
            value=Decimal("51"),
            valid_from=date(2026, 11, 1),
            valid_to=date(2026, 11, 30),
            max_total_uses=10,
            campaign_id="CAMP-1",
        )
    with pytest.raises(ValidationError):
        Coupon(
            code="BADDATES",
            type="fixed_off",
            value=Decimal("50"),
            valid_from=date(2026, 11, 10),
            valid_to=date(2026, 11, 1),
            max_total_uses=10,
            campaign_id="CAMP-1",
        )

    cr = CouponRedemption(code="SAVE10", member_id=uuid4(), txn_id=uuid4(), value_applied=Decimal("50"))
    assert cr.unique_constraints == (("code", "txn_id"),)

    camp = Campaign(
        campaign_id="CAMP-1",
        budget_inr=Decimal("100000"),
        start_date=date(2026, 11, 1),
        end_date=date(2026, 11, 30),
    )
    assert camp.alert_threshold_pct == 80
    with pytest.raises(ValidationError):
        Campaign(
            campaign_id="CAMP-BAD",
            budget_inr=Decimal("1000"),
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 1),
        )
