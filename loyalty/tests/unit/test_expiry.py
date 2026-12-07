
from datetime import date

from loyalty.domain.expiry import ExpiryJob


def sample_earn_entries():
    return [
        {
            "entry_type": "earn",
            "points": 100,
            "used_points": 0,
            "created_at": date(2025, 12, 5),
            "expires_at": date(2026, 12, 5),
            "source_ref": "TXN001"
        },
        {
            "entry_type": "earn",
            "points": 200,
            "used_points": 50,
            "created_at": date(2025, 12, 6),
            "expires_at": date(2026, 12, 6),
            "source_ref": "TXN002"
        },
        {
            "entry_type": "earn",
            "points": 150,
            "used_points": 150,
            "created_at": date(2025, 12, 7),
            "expires_at": date(2026, 12, 7),
            "source_ref": "TXN003"
        }
    ]


def test_expired_points_create_expire_entry():
    job = ExpiryJob()
    entries = sample_earn_entries()

    result = job(entries, date(2026, 12, 6))

    assert len(result) == 1
    assert result[0]["entry_type"] == "expire"
    assert result[0]["points"] == -100


def test_partially_redeemed_points_expire_only_remaining_points():
    job = ExpiryJob()
    entries = sample_earn_entries()

    result = job(entries, date(2026, 12, 7))

    assert result[1]["points"] == -150
    assert result[1]["source_ref"] == "TXN002"


def test_fully_redeemed_points_are_not_expired():
    job = ExpiryJob()
    entries = sample_earn_entries()

    result = job(entries, date(2026, 12, 8))

    assert all(
        entry["source_ref"] != "TXN003"
        for entry in result
    )


def test_points_are_not_expired_before_expiry_date_passes():
    job = ExpiryJob()
    entries = sample_earn_entries()

    result = job(entries, date(2026, 12, 5))

    assert result == []


def test_expiry_entry_is_not_created_twice():
    job = ExpiryJob()
    entries = sample_earn_entries()

    existing_expire_entries = [
        {
            "entry_type": "expire",
            "points": -100,
            "source_ref": "TXN001",
            "created_at": date(2026, 12, 6)
        }
    ]

    result = job(
        entries,
        date(2026, 12, 7),
        existing_expire_entries
    )

    assert all(
        entry["source_ref"] != "TXN001"
        for entry in result
    )


def test_non_earn_entries_are_skipped():
    job = ExpiryJob()

    entries = [
        {
            "entry_type": "redeem",
            "points": -50,
            "used_points": 0,
            "expires_at": date(2025, 12, 1),
            "source_ref": "TXN200"
        },
        {
            "entry_type": "earn",
            "points": 100,
            "used_points": 0,
            "expires_at": date(2026, 12, 10),
            "source_ref": "TXN201"
        }
    ]

    result = job(entries, date(2026, 12, 11))

    assert len(result) == 1
    assert result[0]["source_ref"] == "TXN201"
    assert result[0]["points"] == -100
