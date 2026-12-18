from datetime import datetime

import pytest

from loyalty.domain.tiers import (
    calculate_tier,
    tier_window_start
)


@pytest.mark.parametrize(
    "points, expected_tier",
    [
        (0, "Silver"),
        (1000, "Silver"),
        (4999, "Silver"),
        (5000, "Gold"),
        (10000, "Gold"),
        (19999, "Gold"),
        (20000, "Platinum"),
        (50000, "Platinum")
    ]
)
def test_calculate_tier(points, expected_tier):

    assert calculate_tier(points) == expected_tier


@pytest.mark.parametrize(
    "invalid_points",
    [
        -1,
        True,
        5000.5,
        "5000",
        None
    ]
)
def test_invalid_tier_points(invalid_points):

    with pytest.raises(ValueError):

        calculate_tier(invalid_points)


def test_twelve_month_window():

    today = datetime(2026, 12, 18, 1, 0)

    expected = datetime(2025, 12, 18, 1, 0)

    assert tier_window_start(today) == expected


def test_leap_year_window():

    today = datetime(2024, 2, 29, 1, 0)

    expected = datetime(2023, 2, 28, 1, 0)

    assert tier_window_start(today) == expected