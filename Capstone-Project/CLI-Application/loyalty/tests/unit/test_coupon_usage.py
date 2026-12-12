from datetime import date, timedelta
from uuid import UUID

import pytest

from loyalty.models.coupon import PercentageCoupon
from loyalty.models.coupon_redemption import (
    CouponRedemption,
    CouponRedemptionStore
)


today = date(2026, 12, 1)


@pytest.fixture
def coupon():
    return PercentageCoupon(
        "SAVE20",
        20,
        today,
        today + timedelta(days=30),
        100,
        "C001",
        per_customer_limit=1
    )


@pytest.fixture
def store():
    return CouponRedemptionStore()


def test_redemption_uuid():
    record = CouponRedemption.create(
        "SAVE20", "M001", "TXN001", 200
    )

    assert UUID(record.id).version == 4


def test_first_redemption(store, coupon):
    result = store.redeem(
        coupon, "M001", "TXN001", 1000, today
    )

    assert result["valid"] is True
    assert result["discount_inr"] == 200
    assert "redemption_id" in result


# T-04 Acceptance Test

def test_t04_coupon_reuse(store, coupon):

    first = store.redeem(
        coupon, "M001", "TXN001", 1000, today
    )

    assert first["valid"] is True

    second = store.validate(
        coupon, "M001", 1000, today
    )

    assert second["valid"] is False
    assert second["reason"] == "limit reached"
    assert second["discount_inr"] == 0

    rejected = store.redeem(
        coupon, "M001", "TXN002", 1000, today
    )

    assert rejected["valid"] is False
    assert len(store.get_all()) == 1


def test_different_members(store, coupon):

    first = store.redeem(
        coupon, "M001", "TXN001", 1000, today
    )

    second = store.redeem(
        coupon, "M002", "TXN002", 1000, today
    )

    assert first["valid"] is True
    assert second["valid"] is True
    assert store.total_uses("SAVE20") == 2


def test_duplicate_transaction(store, coupon):

    store.redeem(
        coupon, "M001", "TXN001", 1000, today
    )

    result = store.redeem(
        coupon, "M001", "TXN001", 1000, today
    )

    assert result["valid"] is False
    assert result["reason"] == (
        "already used on this transaction"
    )

    assert len(store.get_all()) == 1


def test_total_usage(store, coupon):

    store.redeem(
        coupon, "M001", "TXN001", 1000, today
    )

    store.redeem(
        coupon, "M002", "TXN002", 1000, today
    )

    assert store.total_uses("SAVE20") == 2


def test_member_usage(store, coupon):

    store.redeem(
        coupon, "M001", "TXN001", 1000, today
    )

    assert store.member_uses("SAVE20", "M001") == 1
    assert store.member_uses("SAVE20", "M002") == 0


def test_maximum_total_uses(store, coupon):

    coupon.max_total_uses = 1

    store.redeem(
        coupon, "M001", "TXN001", 1000, today
    )

    result = store.redeem(
        coupon, "M002", "TXN002", 1000, today
    )

    assert result["valid"] is False
    assert result["reason"] == "exhausted"


def test_expired_coupon(store, coupon):

    result = store.redeem(
        coupon,
        "M001",
        "TXN001",
        1000,
        today + timedelta(days=31)
    )

    assert result["valid"] is False
    assert result["reason"] == "expired"
    assert len(store.get_all()) == 0


def test_stacking_rejection(store, coupon):

    result = store.redeem(
        coupon,
        "M001",
        "TXN001",
        1000,
        today,
        stacking_allowed=False
    )

    assert result["valid"] is False
    assert result["reason"] == "stacking not allowed"
    assert len(store.get_all()) == 0


def test_validation_does_not_record_usage(store, coupon):

    result = store.validate(
        coupon, "M001", 1000, today
    )

    assert result["valid"] is True
    assert store.total_uses("SAVE20") == 0


@pytest.mark.parametrize("code, member_id, txn_id, value", [
    ("", "M001", "TXN001", 200),
    ("SAVE20", "", "TXN001", 200),
    ("SAVE20", "M001", "", 200),
    ("SAVE20", "M001", "TXN001", -200)
])
def test_invalid_redemption(code, member_id, txn_id, value):

    with pytest.raises(ValueError):
        CouponRedemption.create(
            code, member_id, txn_id, value
        )


def test_redemption_str():

    record = CouponRedemption.create(
        "SAVE20", "M001", "TXN001", 200
    )

    assert "SAVE20" in str(record)
    assert "M001" in str(record)


def test_redemption_repr():

    record = CouponRedemption.create(
        "SAVE20", "M001", "TXN001", 200
    )

    assert "CouponRedemption(" in repr(record)
    assert record.id in repr(record)