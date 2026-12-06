"""F-06 / R-06 Coupon validation (domain/coupons.py) - returns {valid, discount_inr, reason}."""
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from domain.coupons import validate_coupon
from domain.errors import InvalidInputError
from models.coupon import Coupon
from models.coupon_redemption import CouponRedemption

TODAY = date(2026, 6, 1)
CART = [{"name": "Shirt", "price": 1000, "quantity": 1}]


def make(code="SAVE20", kind="percent_off", value=20, **kw):
    kw.setdefault("valid_from", date(2026, 1, 1))
    kw.setdefault("valid_to", date(2026, 12, 31))
    return Coupon(code=code, type=kind, value=value, **kw)


def used(code="SAVE20", member="M002", txn="T1"):
    return CouponRedemption(code=code, member_id=member, txn_id=txn)


def run(coupon, redemptions=(), member="M001", cart=CART, **kw):
    kw.setdefault("now", TODAY)
    return validate_coupon(coupon.code, [coupon], list(redemptions), member, cart, **kw)


# ---- valid -------------------------------------------------------------------------------------------
def test_valid_coupon_returns_discount():
    now = datetime(2026, 6, 1, 15, 30)
    coupon = make(valid_from=now - timedelta(days=1), valid_to=now + timedelta(days=5),
                  max_total_uses=100, per_customer_limit=2)
    result = run(coupon, now=now, minimum_basket=500)
    assert result == {"valid": True, "discount_inr": Decimal("200.00"), "reason": None, "detail": None}


def test_valid_on_first_and_last_day_inclusive():
    coupon = make()
    assert run(coupon, now=date(2026, 1, 1))["valid"] is True
    assert run(coupon, now=date(2026, 12, 31))["valid"] is True


def test_coupon_without_dates_or_limits_is_valid():
    assert run(Coupon(code="SAVE20", type="percent_off", value=20))["valid"] is True


def test_empty_cart_is_valid_with_zero_discount():
    result = run(make(), cart=[])
    assert result["valid"] is True and result["discount_inr"] == Decimal("0.00")


# ---- rejection reasons (TDD table) ---------------------------------------------------------------------
def test_unknown_coupon():
    result = validate_coupon("NOPE", [], [], "M001", CART, now=TODAY)
    assert result["valid"] is False and result["reason"] == "unknown coupon"
    assert result["discount_inr"] == Decimal("0.00")


@pytest.mark.parametrize("today", [date(2025, 12, 31), date(2027, 1, 1)])
def test_expired_before_start_or_after_end(today):
    result = run(make(), now=today)
    assert result["valid"] is False and result["reason"] == "expired"


def test_exhausted_when_total_uses_reached():
    result = run(make(max_total_uses=1), [used(member="M002")])
    assert result["valid"] is False and result["reason"] == "exhausted"


def test_limit_reached_when_member_limit_reached_T04():
    result = run(make(per_customer_limit=1), [used(member="M001")])
    assert result["valid"] is False and result["reason"] == "limit reached"


def test_per_customer_limit_defaults_to_one():
    assert run(make(), [used(member="M001")])["reason"] == "limit reached"


def test_member_below_limit_is_valid():
    assert run(make(per_customer_limit=2), [used(member="M001")])["valid"] is True


def test_other_members_and_other_coupons_do_not_count_against_the_member():
    redemptions = [used(member="M002"), used(code="OTHER", member="M001")]
    assert run(make(), redemptions)["valid"] is True


def test_minimum_basket_parameter():
    result = run(make(), cart=[{"price": 100, "quantity": 1}], minimum_basket=500)
    assert result["valid"] is False and result["reason"] == "minimum basket not met"
    assert run(make(), cart=[{"price": 500, "quantity": 1}], minimum_basket=500)["valid"] is True


def test_minimum_basket_from_coupon_attribute():
    coupon = make()
    coupon.min_basket_inr = 800
    assert run(coupon, cart=[{"price": 700, "quantity": 1}])["reason"] == "minimum basket not met"
    assert run(coupon)["valid"] is True


def test_stacking_reason_with_detail():
    result = run(make("B"), applied_coupons=[make("A")])
    assert result["valid"] is False and result["reason"] == "stacking not allowed"
    assert "non-stackable" in result["detail"]


def test_stacking_allows_stackable_applied_coupon():
    assert run(make("B"), applied_coupons=[make("A", stackable=True)])["valid"] is True


def test_second_points_redemption_blocks_coupon():
    assert run(make(), points_redemptions=2)["reason"] == "stacking not allowed"
    assert run(make(), points_redemptions=1)["valid"] is True


def test_same_coupon_already_on_basket_is_rejected():
    coupon = make(stackable=True)
    assert run(coupon, applied_coupons=[coupon])["reason"] == "stacking not allowed"


# ---- check order: date, total uses, per customer, minimum basket, stacking ------------------------------------
def test_expired_is_reported_before_usage_limits():
    coupon = make(max_total_uses=1)
    assert run(coupon, [used(member="M001")], now=date(2027, 6, 1))["reason"] == "expired"


def test_exhausted_is_reported_before_member_limit():
    coupon = make(max_total_uses=1)
    assert run(coupon, [used(member="M001")])["reason"] == "exhausted"


def test_usage_limits_are_reported_before_minimum_basket_and_stacking():
    coupon = make()
    result = run(coupon, [used(member="M001")], cart=[{"price": 1, "quantity": 1}],
                 minimum_basket=500, applied_coupons=[make("A")])
    assert result["reason"] == "limit reached"


def test_minimum_basket_is_reported_before_stacking():
    result = run(make("B"), cart=[{"price": 1, "quantity": 1}], minimum_basket=500,
                 applied_coupons=[make("A")])
    assert result["reason"] == "minimum basket not met"


# ---- malformed requests raise 422 ---------------------------------------------------------------------------------
@pytest.mark.parametrize("code", ["", "   ", None, 123])
def test_blank_code_is_422(code):
    with pytest.raises(InvalidInputError) as err:
        validate_coupon(code, [make()], [], "M001", CART, now=TODAY)
    assert err.value.status_code == 422


@pytest.mark.parametrize("member", [None, "", "  "])
def test_blank_member_is_422(member):
    with pytest.raises(InvalidInputError):
        validate_coupon("SAVE20", [make()], [], member, CART, now=TODAY)


def test_invalid_cart_item_is_422():
    with pytest.raises(InvalidInputError):
        run(make(), cart=[{"price": 100, "quantity": 0}])


def test_invalid_minimum_basket_is_422():
    with pytest.raises(InvalidInputError):
        run(make(), minimum_basket="abc")


def test_code_is_trimmed():
    result = validate_coupon("  SAVE20 ", [make()], [], "M001", CART, now=TODAY)
    assert result["valid"] is True


def test_validation_does_not_modify_redemptions():
    redemptions = [used()]
    run(make(), redemptions)
    assert len(redemptions) == 1