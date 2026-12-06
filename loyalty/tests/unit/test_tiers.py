"""F-03 / R-04 Tiers (domain/tiers.py)."""
from datetime import datetime, timedelta

import pytest

from domain.errors import InvalidInputError
from domain.tiers import (
    DEFAULT_TIER,
    calculate_member_tier,
    calculate_tier,
    get_qualifying_points,
    subtract_12_months,
)
from models.member import LoyaltyMember
from models.points_ledger import PointsLedger


@pytest.fixture
def member():
    return LoyaltyMember(member_id="member1", tier="Silver")


@pytest.fixture
def now():
    return datetime(2026, 12, 5, 1, 0)


def earn_entry(member_id, points, created_at, kind="earn"):
    return PointsLedger(member_id=member_id, entry_type=kind, points=points, created_at=created_at)


# ---- default tier ---------------------------------------------------------------------
def test_default_tier_is_silver():
    assert DEFAULT_TIER == "Silver"
    assert LoyaltyMember().tier == "Silver"


@pytest.mark.parametrize(
    "points, tier",
    [(0, "Silver"), (4999, "Silver"), (5000, "Gold"), (10000, "Gold"),
     (19999, "Gold"), (20000, "Platinum"), (25000, "Platinum")],
)
def test_tier_thresholds(points, tier):
    assert calculate_tier(points) == tier


def test_decimal_and_string_points_accepted():
    assert calculate_tier("5000") == "Gold"
    assert calculate_tier(4999.99) == "Silver"


@pytest.mark.parametrize("points", [-100, "invalid", "Infinity", "NaN", None, True])
def test_invalid_points_rejected(points):
    with pytest.raises(ValueError):
        calculate_tier(points)


def test_negative_points_is_422():
    with pytest.raises(InvalidInputError) as err:
        calculate_tier(-1)
    assert err.value.status_code == 422


def test_custom_tier_rules():
    rules = [(100, "Bronze"), (500, "Gold")]
    assert calculate_tier(50, rules) == "Silver"
    assert calculate_tier(100, rules) == "Bronze"
    assert calculate_tier(900, rules) == "Gold"


# ---- 12 month window ------------------------------------------------------------------------
def test_subtract_12_months(now):
    assert subtract_12_months(now) == datetime(2025, 12, 5, 1, 0)


def test_subtract_12_months_from_leap_day():
    assert subtract_12_months(datetime(2024, 2, 29)) == datetime(2023, 2, 28)


def test_subtract_12_months_keeps_same_day_otherwise():
    assert subtract_12_months(datetime(2025, 2, 28)) == datetime(2024, 2, 28)


def test_points_earned_within_12_months_counted(member, now):
    ledger = [earn_entry(member.member_id, 5000, now - timedelta(days=100))]
    assert calculate_member_tier(member, ledger, now) == "Gold"


def test_points_earned_before_12_months_ignored(member, now):
    ledger = [earn_entry(member.member_id, 20000, now - timedelta(days=400))]
    assert calculate_member_tier(member, ledger, now) == "Silver"


def test_points_at_cutoff_date_counted(member, now):
    ledger = [earn_entry(member.member_id, 5000, subtract_12_months(now))]
    assert calculate_member_tier(member, ledger, now) == "Gold"


def test_points_just_before_cutoff_not_counted(member, now):
    ledger = [earn_entry(member.member_id, 5000, subtract_12_months(now) - timedelta(seconds=1))]
    assert calculate_member_tier(member, ledger, now) == "Silver"


def test_points_after_current_time_ignored(member, now):
    ledger = [earn_entry(member.member_id, 20000, now + timedelta(days=1))]
    assert calculate_member_tier(member, ledger, now) == "Silver"


def test_only_member_points_counted(member, now):
    ledger = [earn_entry(member.member_id, 3000, now - timedelta(days=10)),
              earn_entry("another_member", 5000, now - timedelta(days=10))]
    assert calculate_member_tier(member, ledger, now) == "Silver"


def test_only_earn_entries_counted_and_redemptions_do_not_reduce_tier(member, now):
    ledger = [earn_entry(member.member_id, 5000, now - timedelta(days=10)),
              earn_entry(member.member_id, -4000, now - timedelta(days=5), kind="redeem"),
              earn_entry(member.member_id, -900, now - timedelta(days=4), kind="expire")]
    assert get_qualifying_points(ledger, member.member_id, now) == 5000
    assert calculate_member_tier(member, ledger, now) == "Gold"


def test_redeem_entries_alone_give_silver(member, now):
    ledger = [earn_entry(member.member_id, 3000, now - timedelta(days=10)),
              earn_entry(member.member_id, -5000, now - timedelta(days=5), kind="redeem")]
    assert calculate_member_tier(member, ledger, now) == "Silver"


def test_multiple_earn_entries_are_summed(member, now):
    ledger = [earn_entry(member.member_id, 3000, now - timedelta(days=10)),
              earn_entry(member.member_id, 2500, now - timedelta(days=20))]
    assert calculate_member_tier(member, ledger, now) == "Gold"


def test_platinum_from_multiple_earn_entries(member, now):
    ledger = [earn_entry(member.member_id, 12000, now - timedelta(days=10)),
              earn_entry(member.member_id, 8000, now - timedelta(days=20))]
    assert calculate_member_tier(member, ledger, now) == "Platinum"


def test_member_id_string_is_accepted(now):
    ledger = [earn_entry("member1", 5000, now - timedelta(days=1))]
    assert calculate_member_tier("member1", ledger, now) == "Gold"


def test_calculation_does_not_modify_member(member, now):
    ledger = [earn_entry(member.member_id, 20000, now - timedelta(days=10))]
    calculate_member_tier(member, ledger, now)
    assert member.tier == "Silver"       # caller updates member.tier


def test_empty_ledger_gives_silver(member, now):
    assert calculate_member_tier(member, [], now) == "Silver"