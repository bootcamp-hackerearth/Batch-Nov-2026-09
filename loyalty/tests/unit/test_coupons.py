"""Coupon helpers (domain/coupons.py): cart, validity dates, redemption record.
Discount, stacking and validation have their own files."""
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from domain.coupons import (
    get_subtotal,
    is_within_validity,
    record_coupon_redemption,
    validate_coupon_date,
)
from domain.errors import ConflictError, CouponRejectedError, InvalidInputError
from models.coupon import Coupon
from models.coupon_redemption import CouponRedemption

TODAY = date(2026, 12, 5)


def make(**kw):
    return Coupon(code="TEST", type="fixed_off", value=100, **kw)


# ---- cart subtotal ---------------------------------------------------------------------------
def test_subtotal():
    cart = [{"price": 500, "quantity": 2}, {"price": 200, "quantity": 1}]
    assert get_subtotal(cart) == Decimal("1200")


def test_subtotal_accepts_api_field_names_and_decimals():
    assert get_subtotal([{"unit_price": "19.99", "qty": 3}]) == Decimal("59.97")


def test_empty_cart_subtotal_is_zero():
    assert get_subtotal([]) == Decimal("0")


@pytest.mark.parametrize(
    "item",
    [{"price": -100, "quantity": 1}, {"price": 100, "quantity": 0}, {"price": 100, "quantity": -1},
     {"price": 100, "quantity": 1.5}, {"price": 100, "quantity": True}, {"quantity": 1},
     {"price": 100}, {"price": "abc", "quantity": 1}, {"price": "NaN", "quantity": 1}, 5, None],
)
def test_invalid_cart_items_rejected(item):
    with pytest.raises(InvalidInputError):
        get_subtotal([item])


# ---- R-06 inclusive dates -----------------------------------------------------------------------------
def test_valid_on_start_date():
    assert is_within_validity(make(valid_from=TODAY, valid_to=TODAY + timedelta(days=10)), TODAY)
    assert validate_coupon_date(make(valid_from=TODAY), TODAY) is True


def test_valid_on_end_date():
    assert is_within_validity(make(valid_from=TODAY - timedelta(days=10), valid_to=TODAY), TODAY)
    assert validate_coupon_date(make(valid_to=TODAY), TODAY) is True


def test_not_valid_before_start_date():
    coupon = make(valid_from=TODAY + timedelta(days=1))
    assert is_within_validity(coupon, TODAY) is False
    with pytest.raises(CouponRejectedError) as err:
        validate_coupon_date(coupon, TODAY)
    assert err.value.reason == "expired"


def test_expired_after_end_date():
    coupon = make(valid_from=TODAY - timedelta(days=10), valid_to=TODAY - timedelta(days=1))
    assert is_within_validity(coupon, TODAY) is False
    with pytest.raises(ValueError):
        validate_coupon_date(coupon, TODAY)


def test_open_ended_coupon_is_always_valid():
    assert is_within_validity(make(), TODAY) is True
    assert is_within_validity(make(valid_from=TODAY), date(2099, 1, 1)) is True


def test_datetime_inputs_are_compared_by_date():
    coupon = make(valid_from=datetime(2026, 12, 5, 23, 59), valid_to=datetime(2026, 12, 5, 0, 1))
    assert is_within_validity(coupon, datetime(2026, 12, 5, 12, 0)) is True
    assert is_within_validity(coupon, datetime(2026, 12, 6, 0, 0)) is False


def test_iso_string_dates_are_accepted():
    assert is_within_validity(make(valid_from="2026-12-01", valid_to="2026-12-31"), TODAY) is True
    with pytest.raises(InvalidInputError):
        is_within_validity(make(valid_from="05/12/2026"), TODAY)


# ---- recording a redemption (409 conflicts) ---------------------------------------------------------------------
def test_record_redemption_builds_row():
    now = datetime(2026, 12, 5, 12, 0)
    row = record_coupon_redemption(make(), [], "M001", "TXN-1", Decimal("40"), now)
    assert (row.code, row.member_id, row.txn_id) == ("TEST", "M001", "TXN-1")
    assert row.value_applied == Decimal("40") and row.redeemed_at == now


def test_same_coupon_twice_on_one_transaction_is_409():
    first = record_coupon_redemption(make(per_customer_limit=5), [], "M001", "T1", 10)
    with pytest.raises(ConflictError, match="already used") as err:
        record_coupon_redemption(make(per_customer_limit=5), [first], "M001", "T1", 10)
    assert err.value.status_code == 409


def test_per_customer_limit_is_409():
    first = record_coupon_redemption(make(), [], "M001", "T1", 10)
    with pytest.raises(ConflictError, match="limit reached"):
        record_coupon_redemption(make(), [first], "M001", "T2", 10)


def test_total_uses_exhausted_is_409():
    existing = [CouponRedemption(code="TEST", member_id="M002", txn_id="T1")]
    with pytest.raises(ConflictError, match="exhausted"):
        record_coupon_redemption(make(max_total_uses=1), existing, "M001", "T2", 10)


def test_other_member_can_still_redeem_when_not_exhausted():
    existing = [CouponRedemption(code="TEST", member_id="M002", txn_id="T1")]
    row = record_coupon_redemption(make(max_total_uses=2), existing, "M001", "T2", 10)
    assert row.member_id == "M001"


def test_record_redemption_does_not_modify_the_list():
    existing = []
    record_coupon_redemption(make(), existing, "M001", "T1", 10)
    assert existing == []