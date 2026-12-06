"""F-05 / R-05 Stacking rules (domain/coupons.py)."""
import pytest

from domain.coupons import check_stacking, validate_stacking
from domain.errors import StackingNotAllowedError
from models.coupon import Coupon


def make(code, kind="percent_off", value=10, stackable=False):
    if kind == "buy_x_get_y":
        value = {"buy": 2, "get": 1}
    return Coupon(code=code, type=kind, value=value, stackable=stackable)


def test_stackable_coupons_allowed():
    assert validate_stacking([make("BUY2GET1", "buy_x_get_y", stackable=True),
                              make("SAVE10", stackable=True)]) is True


def test_any_number_of_stackable_coupons_allowed():
    coupons = [make(f"S{i}", stackable=True) for i in range(5)]
    assert validate_stacking(coupons) is True


def test_two_non_stackable_rejected():
    with pytest.raises(StackingNotAllowedError, match="non-stackable"):
        validate_stacking([make("C1", "buy_x_get_y"), make("C2", "buy_x_get_y")])


def test_two_non_stackable_percent_coupons_T05():
    with pytest.raises(StackingNotAllowedError) as err:
        validate_stacking([make("C1", value=10), make("C2", value=20)])
    assert err.value.status_code == 422
    assert str(err.value).startswith("stacking not allowed")


def test_non_stackable_percent_and_fixed_rejected():
    with pytest.raises(StackingNotAllowedError):
        validate_stacking([make("C1", "percent_off"), make("C2", "fixed_off", 100)])


def test_one_non_stackable_with_stackable_allowed():
    assert validate_stacking([make("C1", "buy_x_get_y"),
                              make("C2", "buy_x_get_y", stackable=True)]) is True


def test_one_non_stackable_percent_with_stackable_fixed_allowed():
    assert validate_stacking([make("C1", "percent_off"),
                              make("C2", "fixed_off", 100, stackable=True)]) is True


def test_single_coupon_and_no_coupons_allowed():
    assert validate_stacking([make("C1")]) is True
    assert validate_stacking([]) is True


def test_same_coupon_cannot_be_used_twice_on_one_transaction():
    with pytest.raises(StackingNotAllowedError, match="same coupon"):
        validate_stacking([make("S1", stackable=True), make("S1", stackable=True)])


# ---- points redemptions ------------------------------------------------------------------------------
def test_only_one_points_redemption():
    with pytest.raises(StackingNotAllowedError, match="only one points redemption"):
        validate_stacking([], points_redemptions=2)


def test_one_or_zero_points_redemptions_allowed():
    assert validate_stacking([], points_redemptions=1) is True
    assert validate_stacking([make("A")], points_redemptions=0) is True


def test_points_redemption_combines_with_a_coupon():
    assert validate_stacking([make("A")], points_redemptions=1) is True


@pytest.mark.parametrize("count", [-1, 1.5, "1", None, True])
def test_invalid_points_redemption_count_rejected(count):
    with pytest.raises(ValueError):
        validate_stacking([], points_redemptions=count)


# ---- check_stacking (non-raising form) -------------------------------------------------------------------
def test_check_stacking_returns_none_when_allowed_and_detail_when_not():
    assert check_stacking([make("A")]) is None
    assert "non-stackable" in check_stacking([make("A"), make("B")])
    assert "points redemption" in check_stacking([], 3)
    assert "same coupon" in check_stacking([make("A", stackable=True), make("A", stackable=True)])