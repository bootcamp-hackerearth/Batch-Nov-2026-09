from datetime import date

import pytest

from loyalty.domain.earn import (
    calculate_earned_points,
    calculate_expiry_date
)


# Official T-01 and additional boundary tests
@pytest.mark.parametrize(
    "amount, expected_points",
    [
        (1250, 12),
        (0, 0),
        (50, 0),
        (99.99, 0),
        (100, 1),
        (199.99, 1),
        (250, 2),
        (50000, 500)
    ]
)
def test_earn_points(amount, expected_points):

    assert calculate_earned_points(amount) == expected_points


# Invalid input testing
@pytest.mark.parametrize(
    "invalid_amount",
    [
        -1,
        True,
        "1250",
        None,
        float("nan"),
        float("inf"),
        [],
        214748364800
    ]
)
def test_invalid_amount(invalid_amount):

    with pytest.raises(ValueError):

        calculate_earned_points(invalid_amount)


# Verify 365-day expiry
def test_expiry_date():

    earned_on = date(2026, 12, 17)

    expected_expiry = date(2027, 12, 17)

    assert calculate_expiry_date(earned_on) == expected_expiry


# Verify expiry during leap year
def test_expiry_leap_year():

    earned_on = date(2024, 2, 29)

    expected_expiry = date(2025, 2, 28)

    assert calculate_expiry_date(earned_on) == expected_expiry