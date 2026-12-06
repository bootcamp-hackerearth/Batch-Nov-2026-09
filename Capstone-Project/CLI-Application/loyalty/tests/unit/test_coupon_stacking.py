from datetime import date

from loyalty.models.coupon import Coupon
from loyalty.domain.coupons import (
    check_stacking,
    validate_checkout_coupon
)

today = date(2026, 12, 4)

members = ["M001", "M002"]

percent_coupon = Coupon(
    "SAVE20", "percent_off", 20,
    date(2026, 12, 1),
    date(2026, 12, 31),
    100, "C001"
)

fixed_coupon = Coupon(
    "FLAT100", "fixed_off", 100,
    date(2026, 12, 1),
    date(2026, 12, 31),
    100, "C001"
)

stackable_coupon = Coupon(
    "BUY2GET1", "buy_x_get_y", 1,
    date(2026, 12, 1),
    date(2026, 12, 31),
    100, "C001",
    stackable=True
)


def test_single_coupon():
    assert check_stacking([percent_coupon]) is True


def test_two_discount_coupons():
    assert check_stacking(
        [percent_coupon, fixed_coupon]
    ) is False


def test_stackable_coupon():
    assert check_stacking(
        [percent_coupon, stackable_coupon]
    ) is True


def test_multiple_points_redemptions():
    assert check_stacking(
        [percent_coupon], 2
    ) is False


def test_valid_checkout():
    result = validate_checkout_coupon(
        percent_coupon, "SAVE20",
        "M001", members, 1000, today
    )

    assert result["valid"] is True
    assert result["discount_inr"] == 200


def test_invalid_member():
    result = validate_checkout_coupon(
        percent_coupon, "SAVE20",
        "M999", members, 1000, today
    )

    assert result["reason"] == "invalid member"


def test_invalid_coupon_code():
    result = validate_checkout_coupon(
        percent_coupon, "SAVE50",
        "M001", members, 1000, today
    )

    assert result["reason"] == "invalid coupon code"


def test_minimum_basket():
    result = validate_checkout_coupon(
        percent_coupon, "SAVE20",
        "M001", members, 300, today,
        minimum_basket=500
    )

    assert result["valid"] is False
    assert result["reason"] == "minimum basket amount not met"


def test_member_usage_limit():
    result = validate_checkout_coupon(
        percent_coupon, "SAVE20",
        "M001", members, 1000, today,
        member_uses=1
    )

    assert result["reason"] == "limit reached"


def test_checkout_stacking():
    result = validate_checkout_coupon(
        percent_coupon, "SAVE20",
        "M001", members, 1000, today,
        other_coupons=[fixed_coupon]
    )

    assert result["reason"] == "stacking not allowed"