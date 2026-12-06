"""F-04 Coupon discount amount (domain/coupons.py)."""
from decimal import Decimal

import pytest

from domain.coupons import calculate_coupon_discount, parse_buy_x_get_y
from domain.errors import InvalidInputError
from models.coupon import Coupon

cart_items = [
    {"name": "Shirt", "price": 500, "quantity": 2},
    {"name": "Shoes", "price": 1200, "quantity": 1},
    {"name": "Socks", "price": 100, "quantity": 3},
]   # subtotal 2500, six units, cheapest unit price 100


def coupon(kind, value, **kw):
    return Coupon(code="X", type=kind, value=value, **kw)


# ---- percent_off ---------------------------------------------------------------------------
def test_percent_off():
    assert calculate_coupon_discount(coupon("percent_off", 20), cart_items) == Decimal("500.00")


@pytest.mark.parametrize("value, expected", [(1, "25.00"), (50, "1250.00")])
def test_percent_boundaries_are_inclusive(value, expected):
    assert calculate_coupon_discount(coupon("percent_off", value), cart_items) == Decimal(expected)


@pytest.mark.parametrize("value", [0, 0.5, 0.99, 50.01, 60, -10, "abc", None])
def test_invalid_percentage_rejected(value):
    with pytest.raises(ValueError):
        calculate_coupon_discount(coupon("percent_off", value), cart_items)


def test_invalid_percentage_message_and_status():
    with pytest.raises(InvalidInputError, match="between 1 and 50") as err:
        calculate_coupon_discount(coupon("percent_off", 60), cart_items)
    assert err.value.status_code == 422


def test_discount_is_rounded_half_up_to_two_decimals():
    cart = [{"price": "10.05", "quantity": 1}]
    assert calculate_coupon_discount(coupon("percent_off", 10), cart) == Decimal("1.01")   # 1.005


# ---- fixed_off -----------------------------------------------------------------------------
def test_fixed_off():
    assert calculate_coupon_discount(coupon("fixed_off", 300), cart_items) == Decimal("300.00")


def test_fixed_discount_not_above_subtotal():
    cart = [{"name": "Pen", "price": 50, "quantity": 2}]
    assert calculate_coupon_discount(coupon("fixed_off", 5000), cart) == Decimal("100.00")


def test_negative_fixed_discount_rejected():
    with pytest.raises(InvalidInputError):
        calculate_coupon_discount(coupon("fixed_off", -100), cart_items)


# ---- buy_x_get_y ----------------------------------------------------------------------------
def test_buy_x_get_y():
    # 6 units, buy 2 get 1 -> 2 free units x cheapest price 100
    assert calculate_coupon_discount(coupon("buy_x_get_y", {"buy": 2, "get": 1}), cart_items) == Decimal("200.00")


def test_buy_x_get_y_free_units_use_the_cheapest_unit_price():
    cart = [{"price": 10, "quantity": 1}, {"price": 20, "quantity": 1}, {"price": 100, "quantity": 4}]
    # buy 1 get 1: 6 units -> 3 free units x cheapest (10) per TDD = 30
    assert calculate_coupon_discount(coupon("buy_x_get_y", {"buy": 1, "get": 1}), cart) == Decimal("30.00")


def test_buy_x_get_y_not_enough_units_gives_no_discount():
    cart = [{"price": 100, "quantity": 2}]
    assert calculate_coupon_discount(coupon("buy_x_get_y", {"buy": 2, "get": 1}), cart) == Decimal("0.00")


def test_buy_x_get_y_three_items_cheapest_free():
    cart = [{"price": 100, "quantity": 1}, {"price": 200, "quantity": 1}, {"price": 300, "quantity": 1}]
    assert calculate_coupon_discount(coupon("buy_x_get_y", {"buy": 2, "get": 1}), cart) == Decimal("100.00")


def test_buy_x_get_y_get_more_than_one_free():
    cart = [{"price": 50, "quantity": 5}]
    # buy 3 get 2 -> one group of 5 -> 2 free units
    assert calculate_coupon_discount(coupon("buy_x_get_y", {"buy": 3, "get": 2}), cart) == Decimal("100.00")


@pytest.mark.parametrize("value", [{"buy": 2, "get": 1}, "2+1", (2, 1), [2, 1]])
def test_buy_x_get_y_value_formats(value):
    assert parse_buy_x_get_y(value) == (2, 1)


@pytest.mark.parametrize(
    "value",
    [{"buy": 0, "get": 1}, {"buy": 2, "get": 0}, {"buy": -1, "get": 1}, {"buy": 1.5, "get": 1},
     {"buy": True, "get": 1}, {"buy": 2}, {}, "2", "a+b", 5, None, (1, 2, 3)],
)
def test_buy_x_get_y_invalid_value_rejected(value):
    with pytest.raises(InvalidInputError):
        parse_buy_x_get_y(value)


# ---- general ------------------------------------------------------------------------------------
def test_invalid_coupon_type():
    with pytest.raises(InvalidInputError, match="unsupported"):
        calculate_coupon_discount(coupon("unknown", 10), cart_items)


def test_empty_cart_gives_zero():
    for kind, value in [("percent_off", 20), ("fixed_off", 100), ("buy_x_get_y", {"buy": 1, "get": 1})]:
        assert calculate_coupon_discount(coupon(kind, value), []) == Decimal("0.00")


def test_api_field_names_unit_price_and_qty_are_accepted():
    cart = [{"sku_id": "S1", "unit_price": 500, "qty": 2}]
    assert calculate_coupon_discount(coupon("percent_off", 10), cart) == Decimal("100.00")


def test_discount_never_exceeds_subtotal():
    cart = [{"price": 10, "quantity": 1}]
    assert calculate_coupon_discount(coupon("fixed_off", 999), cart) == Decimal("10.00")