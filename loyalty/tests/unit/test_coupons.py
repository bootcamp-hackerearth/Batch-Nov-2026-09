
from datetime import date
from decimal import Decimal

from loyalty.domain.models import Coupon


def test_coupon_creation():
    coupon = Coupon(
        code="SAVE20",
        type="percent_off",
        value=Decimal("20"),
        valid_from=date(2026, 12, 1),
        valid_to=date(2026, 12, 31),
        max_total_uses=100,
        campaign_id="CAMP001"
    )

    assert coupon.code == "SAVE20"
    assert coupon.type == "percent_off"
    assert coupon.value == Decimal("20")
    assert coupon.campaign_id == "CAMP001"


def test_coupon_default_values():
    coupon = Coupon(
        code="SAVE20",
        type="percent_off",
        value=Decimal("20"),
        valid_from=date(2026, 12, 1),
        valid_to=date(2026, 12, 31),
        max_total_uses=100,
        campaign_id="CAMP001"
    )

    assert coupon.per_customer_limit == 1
    assert coupon.stackable is False
    assert coupon.buy_x is None
    assert coupon.get_y is None


def test_coupon_custom_limits_and_stackable():
    coupon = Coupon(
        code="SAVE30",
        type="fixed_off",
        value=Decimal("100"),
        valid_from=date(2026, 12, 1),
        valid_to=date(2026, 12, 31),
        max_total_uses=200,
        campaign_id="CAMP002",
        per_customer_limit=3,
        stackable=True
    )

    assert coupon.max_total_uses == 200
    assert coupon.per_customer_limit == 3
    assert coupon.stackable is True


def test_buy_x_get_y_coupon_values():
    coupon = Coupon(
        code="BUY2GET1",
        type="buy_x_get_y",
        value=Decimal("0"),
        valid_from=date(2026, 12, 1),
        valid_to=date(2026, 12, 31),
        max_total_uses=50,
        campaign_id="CAMP003",
        buy_x=2,
        get_y=1
    )

    assert coupon.buy_x == 2
    assert coupon.get_y == 1
