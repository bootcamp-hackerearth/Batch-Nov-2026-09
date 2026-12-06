
from datetime import datetime, timezone

import pytest

from loyalty.models import (
    CouponRedemption,
    CouponRedemptionStore
)


def test_redemption_creation():
    record = CouponRedemption(
        "R001", "SAVE20", "M001", "TXN001", 50.0
    )

    assert record.id == "R001"
    assert record.code == "SAVE20"
    assert record.member_id == "M001"
    assert record.txn_id == "TXN001"
    assert record.value_applied == 50.0


def test_redemption_timestamp():
    record = CouponRedemption(
        "R001", "SAVE20", "M001", "TXN001", 50.0
    )

    assert isinstance(record.redeemed_at, datetime)
    assert record.redeemed_at.tzinfo is not None


def test_custom_redemption_timestamp():
    timestamp = datetime(
        2026, 12, 3, tzinfo=timezone.utc
    )

    record = CouponRedemption(
        "R001",
        "SAVE20",
        "M001",
        "TXN001",
        50.0,
        redeemed_at=timestamp
    )

    assert record.redeemed_at == timestamp


def test_composite_unique_key():
    record = CouponRedemption(
        "R001", "SAVE20", "M001", "TXN001", 50.0
    )

    assert record.unique_key() == ("SAVE20", "TXN001")


def test_add_redemption():
    store = CouponRedemptionStore()

    record = CouponRedemption(
        "R001", "SAVE20", "M001", "TXN001", 50.0
    )

    store.add(record)

    assert len(store.get_all()) == 1


def test_duplicate_redemption_rejected():
    store = CouponRedemptionStore()

    first = CouponRedemption(
        "R001", "SAVE20", "M001", "TXN001", 50.0
    )

    duplicate = CouponRedemption(
        "R002", "SAVE20", "M001", "TXN001", 50.0
    )

    store.add(first)

    with pytest.raises(ValueError):
        store.add(duplicate)

    assert len(store.get_all()) == 1


def test_same_coupon_different_transaction():
    store = CouponRedemptionStore()

    store.add(CouponRedemption(
        "R001", "SAVE20", "M001", "TXN001", 50.0
    ))

    store.add(CouponRedemption(
        "R002", "SAVE20", "M001", "TXN002", 50.0
    ))

    assert len(store.get_all()) == 2


def test_different_coupon_same_transaction():
    store = CouponRedemptionStore()

    store.add(CouponRedemption(
        "R001", "SAVE20", "M001", "TXN001", 50.0
    ))

    store.add(CouponRedemption(
        "R002", "FLAT100", "M001", "TXN001", 100.0
    ))

    assert len(store.get_all()) == 2
