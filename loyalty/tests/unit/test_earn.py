"""F-01 / R-01 Earn points (domain/earn.py)."""
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from domain.earn import calculate_earn_points, calculate_earn_points_from_net, record_earn
from domain.errors import InvalidInputError
from models.points_ledger import PointsLedger

T0 = datetime(2026, 1, 1, 10, 0)


# ---- calculate_earn_points -------------------------------------------------
@pytest.mark.parametrize(
    "grand_total, tax, expected",
    [
        (1180, 180, 10),      # net 1000
        (1550, 250, 13),      # net 1300
        (1250, 0, 12),        # T-01
        (99, 0, 0),           # below 100
        (100, 0, 1),          # exactly 100
        (199.99, 0, 1),       # rounded DOWN, never up
        (0, 0, 0),
        (Decimal("1250.75"), 0, 12),
    ],
)
def test_earn_points(grand_total, tax, expected):
    assert calculate_earn_points(grand_total, tax) == expected


def test_tax_defaults_to_zero():
    assert calculate_earn_points(1250) == 12


def test_tax_greater_than_total_rejected():
    with pytest.raises(InvalidInputError, match="tax cannot exceed"):
        calculate_earn_points(100, 150)


@pytest.mark.parametrize("total, tax", [(-100, 0), (100, -1), ("abc", 0), (100, "abc"),
                                        (None, 0), ("NaN", 0), ("Infinity", 0), (True, 0)])
def test_invalid_amounts_rejected(total, tax):
    with pytest.raises(ValueError):
        calculate_earn_points(total, tax)


def test_from_net_amount():
    assert calculate_earn_points_from_net(1250) == 12
    with pytest.raises(InvalidInputError):
        calculate_earn_points_from_net(-1)


# ---- record_earn -----------------------------------------------------------
def test_record_earn_builds_entry_with_365_day_expiry():
    result = record_earn([], "M001", 1300, 50, source_ref="TXN-1", campaign_id="C1", created_at=T0)
    entry = result["entry"]
    assert result["created"] is True and result["points_earned"] == 12
    assert entry.entry_type == "earn" and entry.points == 12
    assert entry.member_id == "M001" and entry.campaign_id == "C1" and entry.source_ref == "TXN-1"
    assert entry.created_at == T0 and entry.expires_at == T0 + timedelta(days=365)


def test_record_earn_is_idempotent_on_member_and_source_ref():
    first = record_earn([], "M001", 5000, source_ref="TXN-1", created_at=T0)
    again = record_earn([first["entry"]], "M001", 9999, source_ref="TXN-1", created_at=T0)
    assert again["created"] is False and again["entry"] is first["entry"]
    assert again["points_earned"] == first["points_earned"]


def test_same_source_ref_for_another_member_is_a_new_earn():
    first = record_earn([], "M001", 5000, source_ref="TXN-1", created_at=T0)
    other = record_earn([first["entry"]], "M002", 5000, source_ref="TXN-1", created_at=T0)
    assert other["created"] is True


def test_zero_points_creates_no_entry():
    result = record_earn([], "M001", 99, created_at=T0)
    assert result == {"entry": None, "points_earned": 0, "created": False}


def test_record_earn_rejects_invalid_amounts_and_keeps_ledger_unchanged():
    ledger = []
    with pytest.raises(InvalidInputError):
        record_earn(ledger, "M001", -5)
    with pytest.raises(InvalidInputError):
        record_earn(ledger, "M001", 100, tax=200)
    assert ledger == []


def test_record_earn_does_not_modify_the_ledger():
    ledger = [PointsLedger(member_id="M001", entry_type="earn", points=10, created_at=T0)]
    record_earn(ledger, "M001", 5000, source_ref="NEW", created_at=T0)
    assert len(ledger) == 1