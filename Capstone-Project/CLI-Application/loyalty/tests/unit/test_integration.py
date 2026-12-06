from datetime import date, timedelta
import pytest

from loyalty.models.member import Member
from loyalty.models.coupon import Coupon
from loyalty.config import EXPIRY_DAYS

from loyalty.domain.earn import earn_points
from loyalty.domain.redeem import redeem_fifo
from loyalty.domain.tiers import calculate_tier
from loyalty.domain.coupons import validate_checkout_coupon
from loyalty.jobs.expiry_job import run_expiry_job
from loyalty.domain.liability import (
    calculate_liability,
    check_budget_alert
)


@pytest.fixture
def today():
    return date(2026, 12, 4)


@pytest.fixture
def member():
    return Member("M001", "mobile_hash", "email_hash")


@pytest.fixture
def entries(today):
    points = earn_points(50000, 0)

    return [
        {
            "entry_id": "E001",
            "available_points": points,
            "created_at": today,
            "expires_at": today + timedelta(days=EXPIRY_DAYS)
        }
    ]


def test_member_registration(member):
    assert member.member_id == "M001"
    assert member.tier == "Silver"


def test_earn_and_redeem(entries, today):
    result = redeem_fifo(entries, 200, today)

    assert result["redeemed_points"] == 200
    assert result["discount"] == 50
    assert result["balance"] == 300


@pytest.mark.parametrize("points", [100, 225, 600])
def test_invalid_redemption(entries, today, points):
    with pytest.raises(ValueError):
        redeem_fifo(entries, points, today)


def test_member_tier_upgrade(member):
    member.tier = calculate_tier(5000)

    assert member.tier == "Gold"


def test_coupon_checkout(member, today):
    coupon = Coupon(
        "SAVE20",
        "percent_off",
        20,
        today,
        today + timedelta(days=30),
        100,
        "C001"
    )

    result = validate_checkout_coupon(
        coupon,
        "SAVE20",
        member.member_id,
        [member.member_id],
        1000,
        today,
        minimum_basket=500
    )

    assert result["valid"] is True
    assert result["discount_inr"] == 200


def test_expiry_workflow(entries, today):
    future_date = today + timedelta(days=366)

    result = run_expiry_job(entries, future_date)

    assert result["expired_points"] == 500
    assert entries[0]["available_points"] == 0


def test_campaign_budget_workflow():
    result = calculate_liability(
        200000, 30000, 100000
    )

    assert result["liability_inr"] == 80000

    assert check_budget_alert(
        result["liability_inr"], 100000
    ) is True