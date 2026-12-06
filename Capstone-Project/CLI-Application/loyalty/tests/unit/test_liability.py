import pytest

from loyalty.domain.liability import calculate_liability


def test_campaign_liability():
    result = calculate_liability(200000, 30000, 100000)

    assert result["liability_inr"] == 80000
    assert result["percent_used"] == 80


def test_points_value():
    result = calculate_liability(1000, 0, 10000)

    assert result["points_value"] == 250


def test_coupon_value():
    result = calculate_liability(0, 500, 10000)

    assert result["liability_inr"] == 500


def test_zero_liability():
    result = calculate_liability(0, 0, 10000)

    assert result["liability_inr"] == 0


def test_remaining_budget():
    result = calculate_liability(1000, 500, 10000)

    assert result["remaining_budget"] == 9250


def test_negative_points():
    with pytest.raises(ValueError):
        calculate_liability(-100, 500, 10000)


def test_negative_coupon_value():
    with pytest.raises(ValueError):
        calculate_liability(1000, -500, 10000)


def test_invalid_budget():
    with pytest.raises(ValueError):
        calculate_liability(1000, 500, 0)