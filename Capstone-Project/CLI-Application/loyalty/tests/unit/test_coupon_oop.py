from datetime import date, timedelta

import pytest

from loyalty.models.coupon import (
    Coupon,
    PercentageCoupon,
    FixedCoupon,
    BuyXGetYCoupon
)


today = date(2026, 12, 1)
end_date = today + timedelta(days=30)


@pytest.fixture
def percentage_coupon():
    return PercentageCoupon(
        "SAVE20", 20, today,
        end_date, 100, "C001"
    )


@pytest.fixture
def fixed_coupon():
    return FixedCoupon(
        "FLAT100", 100, today,
        end_date, 100, "C001"
    )


@pytest.fixture
def buy_coupon():
    return BuyXGetYCoupon(
        "BUY2GET1", 2, 1, today,
        end_date, 100, "C001",
        stackable=True
    )


@pytest.fixture
def items():
    return [
        {
            "sku_id": "P001",
            "qty": 2,
            "unit_price": 350
        },
        {
            "sku_id": "P002",
            "qty": 1,
            "unit_price": 300
        }
    ]


# Inheritance testing

def test_inheritance(
    percentage_coupon,
    fixed_coupon,
    buy_coupon
):
    assert isinstance(percentage_coupon, Coupon)
    assert isinstance(fixed_coupon, Coupon)
    assert isinstance(buy_coupon, Coupon)


# Parent constructor testing

def test_parent_attributes(percentage_coupon):
    assert percentage_coupon.code == "SAVE20"
    assert percentage_coupon.type == "percent_off"
    assert percentage_coupon.campaign_id == "C001"
    assert percentage_coupon.per_customer_limit == 1
    assert percentage_coupon.stackable is False


# Discount calculation tests

def test_percentage_discount(percentage_coupon):
    assert percentage_coupon.calculate_discount(1000) == 200


def test_fixed_discount(fixed_coupon):
    assert fixed_coupon.calculate_discount(1000) == 100


def test_fixed_discount_cap(fixed_coupon):
    assert fixed_coupon.calculate_discount(50) == 50


def test_buy_x_get_y(buy_coupon, items):
    assert buy_coupon.calculate_discount(1000, items) == 300


def test_insufficient_quantity(buy_coupon):
    items = [
        {"sku_id": "P001", "qty": 2, "unit_price": 300}
    ]

    assert buy_coupon.calculate_discount(600, items) == 0


def test_empty_basket(buy_coupon):
    assert buy_coupon.calculate_discount(0, []) == 0


def test_configurable_quantities():
    coupon = BuyXGetYCoupon(
        "BUY3GET2", 3, 2, today,
        end_date, 100, "C001"
    )

    items = [
        {"sku_id": "P001", "qty": 5, "unit_price": 200}
    ]

    assert coupon.calculate_discount(1000, items) == 400


# Polymorphism testing

def test_polymorphism(
    percentage_coupon,
    fixed_coupon,
    buy_coupon,
    items
):
    coupons = [
        percentage_coupon,
        fixed_coupon,
        buy_coupon
    ]

    discounts = [
        coupon.calculate_discount(1000, items)
        for coupon in coupons
    ]

    assert discounts == [200, 100, 300]


# Boundary value testing

@pytest.mark.parametrize("value", [1, 50])
def test_valid_percentage_boundaries(value):
    coupon = PercentageCoupon(
        "SAVE", value, today,
        end_date, 100, "C001"
    )

    assert coupon.value == value


@pytest.mark.parametrize("value", [0, -10, 51, 60])
def test_invalid_percentage(value):
    with pytest.raises(ValueError):
        PercentageCoupon(
            "INVALID", value, today,
            end_date, 100, "C001"
        )


# Invalid quantity testing

@pytest.mark.parametrize("buy_x, get_y", [
    (0, 1),
    (2, 0),
    (-2, 1),
    (2, -1)
])
def test_invalid_buy_get_quantities(buy_x, get_y):
    with pytest.raises(ValueError):
        BuyXGetYCoupon(
            "INVALID", buy_x, get_y,
            today, end_date, 100, "C001"
        )


def test_invalid_dates():
    with pytest.raises(ValueError):
        PercentageCoupon(
            "SAVE20", 20, end_date,
            today, 100, "C001"
        )


def test_invalid_usage_limit():
    with pytest.raises(ValueError):
        PercentageCoupon(
            "SAVE20", 20, today,
            end_date, 0, "C001"
        )


def test_invalid_customer_limit():
    with pytest.raises(ValueError):
        PercentageCoupon(
            "SAVE20", 20, today,
            end_date, 100, "C001",
            per_customer_limit=0
        )


def test_negative_basket(percentage_coupon):
    with pytest.raises(ValueError):
        percentage_coupon.calculate_discount(-100)


# Dunder method testing

def test_coupon_str(percentage_coupon):
    assert str(percentage_coupon) == "SAVE20 - percent_off"


def test_coupon_repr(percentage_coupon):
    assert "Coupon(" in repr(percentage_coupon)
    assert "SAVE20" in repr(percentage_coupon)