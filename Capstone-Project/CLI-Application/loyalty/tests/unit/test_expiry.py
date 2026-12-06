from datetime import date, timedelta

from loyalty.domain.expiry import expire_points
from loyalty.jobs.expiry_job import run_expiry_job

today = date(2026, 12, 4)


def create_entry(points, days_ago):
    created_at = today - timedelta(days=days_ago)

    return {
        "entry_id": "E001",
        "available_points": points,
        "created_at": created_at,
        "expires_at": created_at + timedelta(days=365)
    }


def test_expired_points():
    entries = [create_entry(100, 366)]

    result = expire_points(entries, today)

    assert result["expired_points"] == 100


def test_valid_points():
    entries = [create_entry(100, 100)]

    result = expire_points(entries, today)

    assert result["expired_points"] == 0


def test_expiry_date_boundary():
    entries = [create_entry(100, 365)]

    result = expire_points(entries, today)

    assert result["expired_points"] == 0


def test_already_redeemed_points():
    entries = [create_entry(0, 366)]

    result = expire_points(entries, today)

    assert result["expired_points"] == 0


def test_negative_ledger_entry():
    entries = [create_entry(100, 366)]

    result = expire_points(entries, today)

    assert result["expiry_entries"][0]["points"] == -100
    assert result["expiry_entries"][0]["entry_type"] == "expire"


def test_expiry_job():
    entries = [create_entry(100, 366)]

    run_expiry_job(entries, today)

    assert entries[0]["available_points"] == 0


def test_prevent_duplicate_expiry():
    entries = [create_entry(100, 366)]

    run_expiry_job(entries, today)
    result = run_expiry_job(entries, today)

    assert result["expired_points"] == 0
    assert result["expiry_entries"] == []