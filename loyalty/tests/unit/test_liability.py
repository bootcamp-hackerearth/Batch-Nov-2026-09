
import pytest
from datetime import datetime, timedelta
from decimal import Decimal

from models.points_ledger import PointsLedger
from models.coupon import Coupon
from models.coupon_redemption import CouponRedemption
from models.campaign import Campaign

from domain.liability import (
    calculate_unredeemed_points,
    calculate_points_liability,
    calculate_coupon_liability,
    calculate_campaign_liability,
    calculate_budget_usage
)


@pytest.fixture
def now():
    return datetime(2026, 12, 5, 12, 0)


@pytest.fixture
def campaign():
    return Campaign(
        campaign_id="campaign1",
        budget_inr=10000,
        alert_threshold_pct=80
    )


# Points liability

def test_points_liability_without_redemption(now):
    earn = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=10)
    )

    points = calculate_unredeemed_points(
        "campaign1",
        [earn],
        now
    )

    assert points == 1000


def test_points_liability_value(now):
    earn = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=10)
    )

    liability = calculate_points_liability(
        "campaign1",
        [earn],
        now
    )

    assert liability == Decimal("250.00")


def test_redemption_reduces_points_liability(now):
    earn = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=10)
    )

    redemption = PointsLedger(
        member_id="member1",
        entry_type="redeem",
        points=-400,
        created_at=now - timedelta(days=5)
    )

    points = calculate_unredeemed_points(
        "campaign1",
        [earn, redemption],
        now
    )

    assert points == 600


def test_fifo_redemption(now):
    earn1 = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=500,
        campaign_id="campaign1",
        created_at=now - timedelta(days=20)
    )

    earn2 = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=10)
    )

    redemption = PointsLedger(
        member_id="member1",
        entry_type="redeem",
        points=-600,
        created_at=now - timedelta(days=5)
    )

    points = calculate_unredeemed_points(
        "campaign1",
        [earn1, earn2, redemption],
        now
    )

    # First 500 points are consumed, then 100 from earn2.
    assert points == 900


def test_redemption_only_affects_same_member(now):
    earn1 = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=10)
    )

    redemption = PointsLedger(
        member_id="member2",
        entry_type="redeem",
        points=-500,
        created_at=now - timedelta(days=5)
    )

    points = calculate_unredeemed_points(
        "campaign1",
        [earn1, redemption],
        now
    )

    assert points == 1000


def test_expired_points_excluded(now):
    earn = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=400)
    )

    points = calculate_unredeemed_points(
        "campaign1",
        [earn],
        now
    )

    assert points == 0


def test_custom_expiry_date(now):
    earn = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=10),
        expires_at=now - timedelta(days=1)
    )

    points = calculate_unredeemed_points(
        "campaign1",
        [earn],
        now
    )

    assert points == 0


def test_expiry_entry_reduces_points(now):
    earn = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=10)
    )

    expiry = PointsLedger(
        member_id="member1",
        entry_type="expire",
        points=-300,
        source_ref=str(earn.entry_id),
        created_at=now - timedelta(days=1)
    )

    points = calculate_unredeemed_points(
        "campaign1",
        [earn, expiry],
        now
    )

    assert points == 700


def test_points_from_other_campaign_excluded(now):
    earn1 = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=10)
    )

    earn2 = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=500,
        campaign_id="campaign2",
        created_at=now - timedelta(days=10)
    )

    points = calculate_unredeemed_points(
        "campaign1",
        [earn1, earn2],
        now
    )

    assert points == 1000


def test_redemption_allocated_across_campaigns_fifo(now):
    earn1 = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=500,
        campaign_id="campaign1",
        created_at=now - timedelta(days=20)
    )

    earn2 = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign2",
        created_at=now - timedelta(days=10)
    )

    redemption = PointsLedger(
        member_id="member1",
        entry_type="redeem",
        points=-600,
        created_at=now - timedelta(days=5)
    )

    points_campaign1 = calculate_unredeemed_points(
        "campaign1",
        [earn1, earn2, redemption],
        now
    )

    points_campaign2 = calculate_unredeemed_points(
        "campaign2",
        [earn1, earn2, redemption],
        now
    )

    assert points_campaign1 == 0
    assert points_campaign2 == 900


# Coupon liability

def test_coupon_liability_without_redemptions():
    coupon = Coupon(
        code="SAVE100",
        type="fixed_off",
        value=100,
        campaign_id="campaign1"
    )

    liability = calculate_coupon_liability(
        "campaign1",
        [coupon],
        []
    )

    assert liability == Decimal("100")


def test_coupon_liability_after_redemption():
    coupon = Coupon(
        code="SAVE100",
        type="fixed_off",
        value=100,
        campaign_id="campaign1"
    )

    redemption = CouponRedemption(
        code="SAVE100",
        member_id="member1",
        value_applied=40
    )

    liability = calculate_coupon_liability(
        "campaign1",
        [coupon],
        [redemption]
    )

    assert liability == Decimal("60")


def test_coupon_liability_cannot_be_negative():
    coupon = Coupon(
        code="SAVE100",
        type="fixed_off",
        value=100,
        campaign_id="campaign1"
    )

    redemption = CouponRedemption(
        code="SAVE100",
        member_id="member1",
        value_applied=150
    )

    liability = calculate_coupon_liability(
        "campaign1",
        [coupon],
        [redemption]
    )

    assert liability == Decimal("0")


def test_other_campaign_coupon_excluded():
    coupon = Coupon(
        code="SAVE100",
        type="fixed_off",
        value=100,
        campaign_id="campaign2"
    )

    liability = calculate_coupon_liability(
        "campaign1",
        [coupon],
        []
    )

    assert liability == Decimal("0")


def test_percentage_coupon_liability_not_supported():
    coupon = Coupon(
        code="PERCENT10",
        type="percent_off",
        value=10,
        campaign_id="campaign1"
    )

    with pytest.raises(ValueError):
        calculate_coupon_liability(
            "campaign1",
            [coupon],
            []
        )


# Total campaign liability

def test_campaign_liability(now):
    earn = PointsLedger(
        member_id="member1",
        entry_type="earn",
        points=1000,
        campaign_id="campaign1",
        created_at=now - timedelta(days=10)
    )

    coupon = Coupon(
        code="SAVE100",
        type="fixed_off",
        value=100,
        campaign_id="campaign1"
    )

    total = calculate_campaign_liability(
        "campaign1",
        [earn],
        [coupon],
        [],
        now
    )

    # ₹250 points liability + ₹100 coupon liability.
    assert total == Decimal("350.00")


# Budget usage and alert

def test_budget_usage_below_threshold(campaign):
    result = calculate_budget_usage(
        Decimal("5000"),
        campaign
    )

    assert result["usage_percentage"] == Decimal("50")
    assert result["alert"] is False


def test_budget_usage_at_80_percent(campaign):
    result = calculate_budget_usage(
        Decimal("8000"),
        campaign
    )

    assert result["usage_percentage"] == Decimal("80")
    assert result["alert"] is True


def test_budget_usage_above_threshold(campaign):
    result = calculate_budget_usage(
        Decimal("9000"),
        campaign
    )

    assert result["usage_percentage"] == Decimal("90")
    assert result["alert"] is True


def test_budget_usage_invalid_zero_budget():
    campaign = Campaign(
        budget_inr=0,
        alert_threshold_pct=80
    )

    with pytest.raises(ValueError):
        calculate_budget_usage(100, campaign)


def test_negative_liability_rejected(campaign):
    with pytest.raises(ValueError):
        calculate_budget_usage(-100, campaign)


def test_invalid_threshold_rejected():
    campaign = Campaign(
        budget_inr=10000,
        alert_threshold_pct=110
    )

    with pytest.raises(ValueError):
        calculate_budget_usage(5000, campaign)
