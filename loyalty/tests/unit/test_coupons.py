
from datetime import date
from decimal import Decimal

from domain.models import Coupon


def test_coupon_creation():
    coupon = Coupon(
        code="SAVE20",
        type="percent_off",
        value=Decimal("20"),
        valid_from=date(2026, 12, 1),
        valid_to=date(2026, 12, 31),
        max_total_uses=100,
        campaign_id="CAMP001",
        per_customer_limit=2,
        stackable=True
    )

    assert coupon.code == "SAVE20"
    assert coupon.type == "percent_off"
    assert coupon.value == Decimal("20")
    assert coupon.valid_from == date(2026, 12, 1)
    assert coupon.valid_to == date(2026, 12, 31)
    assert coupon.max_total_uses == 100
    assert coupon.per_customer_limit == 2
    assert coupon.stackable is True
    assert coupon.campaign_id == "CAMP001"


def test_coupon_default_values():
    coupon = Coupon(
        code="FLAT50",
        type="fixed_off",
        value=Decimal("50"),
        valid_from=date(2026, 12, 1),
        valid_to=date(2026, 12, 31),
        max_total_uses=200,
        campaign_id="CAMP002"
    )

    assert coupon.per_customer_limit == 1
    assert coupon.stackable is False


def test_coupon_custom_limits():
    coupon = Coupon(
        code="SPECIAL",
        type="fixed_off",
        value=Decimal("100"),
        valid_from=date(2026, 12, 1),
        valid_to=date(2026, 12, 31),
        max_total_uses=500,
        campaign_id="CAMP003",
        per_customer_limit=3,
        stackable=True
    )

    assert coupon.max_total_uses == 500
    assert coupon.per_customer_limit == 3
    assert coupon.stackable is True
