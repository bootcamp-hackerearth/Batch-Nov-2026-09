from datetime import date
import pytest

from loyalty.domain.tiers import calculate_member_tier


def sample_earn_entries():
    return [
        {
            "entry_type": "earn",
            "points": 3000,
            "created_at": date(2026, 6, 1)
        },
        {
            "entry_type": "earn",
            "points": 2500,
            "created_at": date(2026, 9, 1)
        },
        {
            "entry_type": "earn",
            "points": 1000,
            "created_at": date(2025, 10, 1)
        }
    ]


def test_silver_tier():
    entries = [
        {
            "entry_type": "earn",
            "points": 3000,
            "created_at": date(2026, 6, 1)
        }
    ]

    result = calculate_member_tier(
        entries,
        date(2026, 12, 5)
    )

    assert result == "Silver"


def test_gold_tier():
    entries = sample_earn_entries()

    result = calculate_member_tier(
        entries,
        date(2026, 12, 5)
    )

    assert result == "Gold"


def test_platinum_tier():
    entries = [
        {
            "entry_type": "earn",
            "points": 20000,
            "created_at": date(2026, 6, 1)
        }
    ]

    result = calculate_member_tier(
        entries,
        date(2026, 12, 5)
    )

    assert result == "Platinum"


def test_old_points_are_not_counted():
    entries = [
        {
            "entry_type": "earn",
            "points": 10000,
            "created_at": date(2025, 12, 4)
        }
    ]

    result = calculate_member_tier(
        entries,
        date(2026, 12, 5)
    )

    assert result == "Silver"


def test_start_date_is_included():
    entries = [
        {
            "entry_type": "earn",
            "points": 5000,
            "created_at": date(2025, 12, 5)
        }
    ]

    result = calculate_member_tier(
        entries,
        date(2026, 12, 5)
    )

    assert result == "Gold"


def test_future_points_are_not_counted():
    entries = [
        {
            "entry_type": "earn",
            "points": 20000,
            "created_at": date(2026, 12, 6)
        }
    ]

    result = calculate_member_tier(
        entries,
        date(2026, 12, 5)
    )

    assert result == "Silver"


def test_redeemed_points_are_still_counted_as_earned():
    entries = [
        {
            "entry_type": "earn",
            "points": 5000,
            "used_points": 4500,
            "created_at": date(2026, 6, 1)
        }
    ]

    result = calculate_member_tier(
        entries,
        date(2026, 12, 5)
    )

    assert result == "Gold"


def test_non_earn_entries_are_skipped():
    entries = [
        {
            "entry_type": "redeem",
            "points": 20000,
            "created_at": date(2026, 6, 1)
        }
    ]

    result = calculate_member_tier(
        entries,
        date(2026, 12, 5)
    )

    assert result == "Silver"


def test_invalid_earned_points():
    entries = [
        {
            "entry_type": "earn",
            "points": -100,
            "created_at": date(2026, 6, 1)
        }
    ]

    with pytest.raises(ValueError):
        calculate_member_tier(
            entries,
            date(2026, 12, 5)
        )


def test_invalid_today_type():
    with pytest.raises(TypeError):
        calculate_member_tier(
            [],
            "2026-12-05"
        )


def test_leap_year_date_handling():
    entries = [
        {
            "entry_type": "earn",
            "points": 5000,
            "created_at": date(2023, 2, 28)
        }
    ]

    result = calculate_member_tier(
        entries,
        date(2024, 2, 29)
    )

    assert result == "Gold"


def test_missing_created_at_field():
    entries = [
        {
            "entry_type": "earn",
            "points": 5000
        }
    ]

    with pytest.raises(ValueError):
        calculate_member_tier(
            entries,
            date(2026, 12, 5)
        )


def test_invalid_created_at_type():
    entries = [
        {
            "entry_type": "earn",
            "points": 5000,
            "created_at": "2026-12-05"
        }
    ]

    with pytest.raises(TypeError):
        calculate_member_tier(
            entries,
            date(2026, 12, 5)
        )
