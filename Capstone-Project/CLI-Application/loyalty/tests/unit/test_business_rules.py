from datetime import date
import pytest

from loyalty.domain.tiers import calculate_tier
from loyalty.domain.liability import check_budget_alert
from loyalty.domain.coupons import validate_coupon, check_stacking
from loyalty.models.coupon import Coupon


@pytest.mark.parametrize("points, expected", [
    (0, "Silver"),
    (4999, "Silver"),
    (5000, "Gold"),
    (19999, "Gold"),
    (20000, "Platinum"),
    (25000, "Platinum")
])
def test_membership_tier(points, expected):
    assert calculate_tier(points) == expected


def test_negative_points():
    with pytest.raises(ValueError):
        calculate_tier(-100)


@pytest.mark.parametrize("liability, expected", [
    (79000, False),
    (80000, True),
    (81000, True),
    (100000, True)
])
def test_budget_alert(liability, expected):
    assert check_budget_alert(
        liability, 100000
    ) is expected


def test_invalid_budget():
    with pytest.raises(ValueError):
        check_budget_alert(1000, 0)


coupon = Coupon(
    "SAVE20",
    "percent_off",
    20,
    date(2026, 12, 1),
    date(2026, 12, 31),
    100,
    "C001"
)


def test_valid_from_date():
    result = validate_coupon(
        coupon, 1000, date(2026, 12, 1)
    )

    assert result["valid"] is True


def test_valid_to_date():
    result = validate_coupon(
        coupon, 1000, date(2026, 12, 31)
    )

    assert result["valid"] is True


def test_before_validity():
    result = validate_coupon(
        coupon, 1000, date(2026, 11, 30)
    )

    assert result["valid"] is False


def test_after_validity():
    result = validate_coupon(
        coupon, 1000, date(2027, 1, 1)
    )

    assert result["valid"] is False


def test_non_stackable_coupons():
    assert check_stacking([coupon, coupon]) is False


def test_single_points_redemption():
    assert check_stacking([coupon], 1) is True


def test_multiple_points_redemptions():
    assert check_stacking([coupon], 2) is False