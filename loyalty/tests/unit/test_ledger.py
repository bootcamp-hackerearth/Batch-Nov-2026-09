"""Shared ledger replay (domain/ledger.py) - balances, expiry rule, FIFO allocation."""
from datetime import datetime, timedelta

from domain.ledger import (
    allocate_ledger,
    as_of,
    calculate_expiry_date,
    effective_expires_at,
    get_available_points,
    get_balance,
    get_expiring_points,
    get_ledger_balance,
    is_expired,
)
from models.points_ledger import PointsLedger

T0 = datetime(2026, 1, 1, 10, 0)


def entry(kind, points, at=T0, member="M", **kw):
    return PointsLedger(member_id=member, entry_type=kind, points=points, created_at=at, **kw)


def test_expiry_date_is_365_days_after_earning():
    assert calculate_expiry_date(T0) == T0 + timedelta(days=365)


def test_effective_expires_at_prefers_stored_value_else_falls_back():
    stored = entry("earn", 10, expires_at=T0 + timedelta(days=5))
    assert effective_expires_at(stored) == T0 + timedelta(days=5)
    assert effective_expires_at(entry("earn", 10)) == T0 + timedelta(days=365)


def test_is_expired_boundary_is_inclusive():
    assert is_expired(T0, T0) is True
    assert is_expired(T0, T0 - timedelta(seconds=1)) is False


def test_as_of_hides_future_entries_without_modifying_ledger():
    ledger = [entry("earn", 10, T0), entry("earn", 20, T0 + timedelta(days=5))]
    assert len(as_of(ledger, T0 + timedelta(days=1))) == 1
    assert len(ledger) == 2


def test_allocation_consumes_oldest_first_and_ignores_input_order():
    old, new = entry("earn", 100, T0), entry("earn", 300, T0 + timedelta(days=10))
    redeem = entry("redeem", -200, T0 + timedelta(days=20))
    buckets = allocate_ledger([new, redeem, old])
    assert buckets[str(old.entry_id)]["remaining"] == 0
    assert buckets[str(new.entry_id)]["remaining"] == 200


def test_redeem_cannot_consume_points_that_were_already_expired_at_that_time():
    earn = entry("earn", 100, T0, expires_at=T0 + timedelta(days=10))
    redeem = entry("redeem", -50, T0 + timedelta(days=20))
    assert allocate_ledger([earn, redeem])[str(earn.entry_id)]["remaining"] == 100


def test_expire_entry_zeroes_its_earn_entry_only():
    a, b = entry("earn", 100), entry("earn", 200)
    expire = entry("expire", -100, T0 + timedelta(days=400), source_ref=str(a.entry_id))
    buckets = allocate_ledger([a, b, expire])
    assert buckets[str(a.entry_id)]["remaining"] == 0
    assert buckets[str(b.entry_id)]["remaining"] == 200


def test_negative_reverse_is_a_debit_and_positive_reverse_is_a_credit():
    earn = entry("earn", 300)
    debit = entry("reverse", -100, T0 + timedelta(days=1))
    credit = entry("reverse", 40, T0 + timedelta(days=2))
    now = T0 + timedelta(days=3)
    assert get_available_points([earn, debit], "M", now) == 200
    assert get_available_points([earn, debit, credit], "M", now) == 240


def test_balance_never_goes_below_zero_when_debits_exceed_credits():
    ledger = [entry("earn", 100), entry("redeem", -300, T0 + timedelta(days=1))]
    assert get_available_points(ledger, "M", T0 + timedelta(days=2)) == 0


def test_available_balance_excludes_expired_points_even_before_the_job_runs():
    ledger = [entry("earn", 100, T0), entry("earn", 50, T0 + timedelta(days=300))]
    now = T0 + timedelta(days=400)
    assert get_available_points(ledger, "M", now) == 50
    assert get_ledger_balance(ledger, "M") == 150      # raw sum still includes it
    assert get_balance(ledger, "M", now) == 50


def test_balances_are_per_member():
    ledger = [entry("earn", 100, member="A"), entry("earn", 70, member="B")]
    now = T0 + timedelta(days=1)
    assert get_available_points(ledger, "A", now) == 100
    assert get_available_points(ledger, "B", now) == 70
    assert get_ledger_balance(ledger, "C") == 0


def test_expiring_points_within_30_days():
    ledger = [
        entry("earn", 100, T0),                        # expires day 365
        entry("earn", 40, T0 + timedelta(days=100)),   # expires day 465
    ]
    now = T0 + timedelta(days=340)
    assert get_expiring_points(ledger, "M", now) == 100
    assert get_expiring_points(ledger, "M", now, days=200) == 140
    assert get_expiring_points(ledger, "M", T0 + timedelta(days=366)) == 0