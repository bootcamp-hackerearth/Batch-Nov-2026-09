"""R-01 / R-02 / R-03 value rules (domain/rules.py)."""
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

import domain.earn
import domain.ledger
from domain.errors import InvalidInputError
from domain.rules import (
    calculate_earn_points,
    calculate_points_expiry,
    calculate_redemption_value,
    validate_redemption_points,
)


# R-01 ---------------------------------------------------------------------
@pytest.mark.parametrize(
    "amount, expected",
    [(100, 1), (500, 5), (999, 9), (1000, 10), (99, 0), (250.50, 2), (0, 0)],
)
def test_calculate_earn_points(amount, expected):
    assert calculate_earn_points(amount) == expected


def test_earn_points_with_decimal():
    assert calculate_earn_points(Decimal("1250.75")) == 12


@pytest.mark.parametrize("amount", [-100, -1, "invalid", None, "NaN", "Infinity"])
def test_invalid_earn_amount(amount):
    with pytest.raises(ValueError):
        calculate_earn_points(amount)


def test_earn_rule_has_a_single_implementation():
    from domain import rules
    assert rules.calculate_earn_points is domain.earn.calculate_earn_points


# R-02 ---------------------------------------------------------------------
@pytest.mark.parametrize("points", [200, 250, 300, 500, 1000])
def test_valid_redemption_points(points):
    assert validate_redemption_points(points) is True


@pytest.mark.parametrize(
    "points", [0, 50, 100, 150, 199, 201, 225, -200, 250.5, True, "200", None]
)
def test_invalid_redemption_points(points):
    with pytest.raises(ValueError):
        validate_redemption_points(points)


def test_invalid_redemption_is_a_422():
    with pytest.raises(InvalidInputError) as err:
        validate_redemption_points(150)
    assert err.value.status_code == 422


@pytest.mark.parametrize("points, value", [(200, "50.00"), (250, "62.50"), (500, "125.00")])
def test_calculate_redemption_value(points, value):
    assert calculate_redemption_value(points) == Decimal(value)


def test_redemption_value_validates_points():
    with pytest.raises(ValueError):
        calculate_redemption_value(150)


# R-03 ---------------------------------------------------------------------
def test_calculate_points_expiry():
    earned = datetime(2025, 1, 1)
    assert calculate_points_expiry(earned) == earned + timedelta(days=365)


def test_calculate_points_expiry_leap_year():
    earned = datetime(2024, 2, 29)
    assert calculate_points_expiry(earned) == earned + timedelta(days=365)


def test_expiry_rule_has_a_single_implementation():
    assert calculate_points_expiry is domain.ledger.calculate_expiry_date