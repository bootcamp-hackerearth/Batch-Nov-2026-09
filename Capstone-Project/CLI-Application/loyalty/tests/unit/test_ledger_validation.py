from datetime import datetime, date, timedelta, timezone
from uuid import UUID

import pytest

from loyalty.models.points_ledger import PointsLedger
from loyalty.config import EXPIRY_DAYS


@pytest.fixture
def created_at():
    return datetime(2026, 12, 1, tzinfo=timezone.utc)


def test_ledger_uuid(created_at):
    entry = PointsLedger.create(
        "M001", "earn", 500, "TXN001",
        created_at=created_at
    )

    assert UUID(entry.entry_id).version == 4


def test_positive_earn_entry():
    entry = PointsLedger.create(
        "M001", "earn", 500, "TXN001"
    )

    assert entry.points == 500
    assert entry.entry_type == "earn"


def test_earn_expiry_date(created_at):
    entry = PointsLedger.create(
        "M001", "earn", 500, "TXN001",
        created_at=created_at
    )

    expected = (
        created_at.date() + timedelta(days=EXPIRY_DAYS)
    )

    assert entry.expires_at == expected


def test_redeem_entry():
    entry = PointsLedger.create(
        "M001", "redeem", -200, "TXN002"
    )

    assert entry.points == -200
    assert entry.expires_at is None


def test_expire_entry():
    entry = PointsLedger.create(
        "M001", "expire", -100, "E001"
    )

    assert entry.points == -100
    assert entry.expires_at is None


@pytest.mark.parametrize("points", [200, -200])
def test_reverse_entry(points):
    entry = PointsLedger.create(
        "M001", "reverse", points, "TXN003"
    )

    assert entry.points == points
    assert entry.expires_at is None


@pytest.mark.parametrize("entry_type, points", [
    ("earn", -100),
    ("earn", 0),
    ("redeem", 200),
    ("expire", 100),
    ("reverse", 0),
    ("invalid", 100),
    ("earn", 10.5),
    ("earn", True)
])
def test_invalid_ledger_entries(entry_type, points):

    with pytest.raises(ValueError):
        PointsLedger.create(
            "M001", entry_type, points, "TXN004"
        )


def test_expiry_boundary(created_at):
    entry = PointsLedger.create(
        "M001", "earn", 100, "TXN001",
        created_at=created_at
    )

    day_365 = created_at.date() + timedelta(days=365)
    day_366 = created_at.date() + timedelta(days=366)

    assert entry.is_expired(day_365) is False
    assert entry.is_expired(day_366) is True


def test_non_earn_expiry():
    entry = PointsLedger.create(
        "M001", "redeem", -200, "TXN002"
    )

    assert entry.is_expired(date.today()) is False


def test_campaign_attribution():
    entry = PointsLedger.create(
        "M001", "earn", 500, "TXN001",
        campaign_id="C001"
    )

    assert entry.campaign_id == "C001"


def test_ledger_str():
    entry = PointsLedger.create(
        "M001", "earn", 500, "TXN001"
    )

    assert str(entry) == "EARN: 500 points"


def test_ledger_repr():
    entry = PointsLedger.create(
        "M001", "earn", 500, "TXN001"
    )

    assert "PointsLedger(" in repr(entry)
    assert entry.entry_id in repr(entry)