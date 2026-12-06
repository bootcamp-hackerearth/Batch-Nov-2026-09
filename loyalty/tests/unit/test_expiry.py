"""F-07 Expiry job (domain/expiry.py)."""
from datetime import datetime, timedelta

import pytest

from domain.expiry import calculate_expiry_date, create_expiry_entries
from domain.ledger import get_available_points, get_ledger_balance
from models.points_ledger import PointsLedger


@pytest.fixture
def dates():
    return {"earned": datetime(2025, 1, 1), "now": datetime(2026, 1, 2)}


def create_earn(member_id, points, created_at, expires_at=None, campaign_id=None):
    return PointsLedger(member_id=member_id, entry_type="earn", points=points,
                        created_at=created_at, expires_at=expires_at, campaign_id=campaign_id)


def create_redeem(member_id, points, created_at):
    return PointsLedger(member_id=member_id, entry_type="redeem", points=-points, created_at=created_at)


def test_calculate_expiry_date(dates):
    assert calculate_expiry_date(dates["earned"]) == dates["earned"] + timedelta(days=365)


def test_points_not_expired():
    ledger = [create_earn("M001", 500, datetime(2026, 1, 1))]
    assert create_expiry_entries(ledger, datetime(2026, 6, 1)) == []


def test_expire_all_unredeemed_points(dates):
    earn = create_earn("M001", 500, dates["earned"], campaign_id="C1")
    result = create_expiry_entries([earn], dates["now"])
    assert len(result) == 1
    entry = result[0]
    assert entry.points == -500 and entry.entry_type == "expire" and entry.member_id == "M001"
    assert entry.source_ref == str(earn.entry_id)
    assert entry.campaign_id == "C1"
    assert entry.created_at == dates["now"]


def test_expire_remaining_points_after_partial_redemption(dates):
    ledger = [create_earn("M001", 500, dates["earned"]),
              create_redeem("M001", 200, datetime(2025, 6, 1))]
    result = create_expiry_entries(ledger, dates["now"])
    assert [e.points for e in result] == [-300]


def test_fully_redeemed_points_should_not_expire(dates):
    ledger = [create_earn("M001", 500, dates["earned"]),
              create_redeem("M001", 500, datetime(2025, 6, 1))]
    assert create_expiry_entries(ledger, dates["now"]) == []


def test_member_isolation(dates):
    ledger = [create_earn("M001", 500, dates["earned"]),
              create_earn("M002", 300, dates["earned"]),
              create_redeem("M001", 200, datetime(2025, 6, 1))]
    by_member = {e.member_id: e.points for e in create_expiry_entries(ledger, dates["now"])}
    assert by_member == {"M001": -300, "M002": -300}


def test_no_duplicate_expiry_entries(dates):
    ledger = [create_earn("M001", 500, dates["earned"])]
    first = create_expiry_entries(ledger, dates["now"])
    ledger.extend(first)
    assert len(first) == 1
    assert create_expiry_entries(ledger, dates["now"]) == []


def test_balance_never_goes_below_zero(dates):
    ledger = [create_earn("M001", 500, dates["earned"]),
              create_redeem("M001", 700, datetime(2025, 6, 1))]
    assert create_expiry_entries(ledger, dates["now"]) == []


def test_points_expire_on_expiry_date(dates):
    earn = create_earn("M001", 500, dates["earned"], expires_at=dates["now"])
    assert [e.points for e in create_expiry_entries([earn], dates["now"])] == [-500]


def test_points_expire_only_after_expires_at_when_set(dates):
    earn = create_earn("M001", 500, dates["earned"], expires_at=dates["now"] + timedelta(seconds=1))
    assert create_expiry_entries([earn], dates["now"]) == []


def test_previously_expired_points_are_not_expired_again(dates):
    earn = create_earn("M001", 500, dates["earned"])
    previous = PointsLedger(member_id="M001", entry_type="expire", points=-500,
                            source_ref=str(earn.entry_id), created_at=dates["now"] - timedelta(days=1))
    assert create_expiry_entries([earn, previous], dates["now"]) == []


# ---- consistency fixes ----------------------------------------------------------
def test_earn_without_expires_at_uses_365_day_rule_T06_boundary():
    t0 = datetime(2026, 1, 1, 10)
    ledger = [create_earn("M001", 100, t0)]
    assert create_expiry_entries(ledger, t0 + timedelta(days=364)) == []
    assert create_expiry_entries(ledger, t0 + timedelta(days=365))[0].points == -100
    assert create_expiry_entries(ledger, t0 + timedelta(days=366))[0].points == -100


def test_t06_balance_is_zero_and_expire_entry_exists():
    t0 = datetime(2026, 1, 1, 10)
    ledger = [create_earn("M001", 100, t0, expires_at=t0 + timedelta(days=365))]
    now = t0 + timedelta(days=366)
    ledger.extend(create_expiry_entries(ledger, now))
    assert get_ledger_balance(ledger, "M001") == 0
    assert get_available_points(ledger, "M001", now) == 0
    assert [e.points for e in ledger if e.entry_type == "expire"] == [-100]


def test_reversed_points_do_not_expire_again():
    t0 = datetime(2026, 1, 1)
    ledger = [create_earn("M001", 300, t0),
              PointsLedger(member_id="M001", entry_type="reverse", points=-300,
                           created_at=t0 + timedelta(days=10))]
    assert create_expiry_entries(ledger, t0 + timedelta(days=400)) == []


def test_partial_reverse_leaves_only_remainder_to_expire():
    t0 = datetime(2026, 1, 1)
    ledger = [create_earn("M001", 300, t0),
              PointsLedger(member_id="M001", entry_type="reverse", points=-100,
                           created_at=t0 + timedelta(days=10))]
    assert [e.points for e in create_expiry_entries(ledger, t0 + timedelta(days=400))] == [-200]


def test_redemption_made_after_expiry_cannot_hide_expired_points(dates):
    earn = create_earn("M001", 500, dates["earned"])
    late_redeem = create_redeem("M001", 200, dates["now"] - timedelta(days=1))
    # the redeem entry exists but could not consume points that were already expired
    result = create_expiry_entries([earn, late_redeem], dates["now"])
    assert [e.points for e in result] == [-500]


def test_ledger_is_not_modified_and_future_entries_are_ignored(dates):
    ledger = [create_earn("M001", 500, dates["earned"]),
              create_earn("M001", 100, dates["now"] + timedelta(days=5))]
    result = create_expiry_entries(ledger, dates["now"])
    assert len(ledger) == 2
    assert [e.points for e in result] == [-500]


def test_one_expiry_entry_per_expired_earn_entry(dates):
    ledger = [create_earn("M001", 100, dates["earned"]), create_earn("M001", 200, dates["earned"])]
    assert sorted(e.points for e in create_expiry_entries(ledger, dates["now"])) == [-200, -100]