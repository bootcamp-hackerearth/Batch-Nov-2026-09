from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from domain.earn import (
    InvalidEarnAmountError,
    calculate_earn_points,
    calculate_net_amount,
    earn_points,
)


def test_calculate_net_amount():
    net = calculate_net_amount(
        grand_total=Decimal("1500.00"),
        tax=Decimal("150.00"),
        discounts=Decimal("50.00"),
        coupons=Decimal("50.00"),
    )
    assert net == Decimal("1250.00")


def test_calculate_earn_points_rounds_down_and_rejects_negative():
    assert calculate_earn_points(1250) == 12  # T-01
    assert calculate_earn_points(Decimal("199.99")) == 1
    assert calculate_earn_points(99) == 0
    with pytest.raises(InvalidEarnAmountError):
        calculate_earn_points(-1)


def test_earn_points_creates_ledger_entry_with_expiry_and_idempotency():
    member_id = uuid4()
    d0 = date(2026, 11, 15)

    res = earn_points(member_id, "txn-1", 1250, earn_date=d0, campaign_id="CAMP-1")
    assert res.points_earned == 12
    assert res.balance == 12
    assert res.already_recorded is False
    assert res.earn_entry is not None
    assert res.earn_entry.expires_at == d0 + timedelta(days=365)
    assert res.earn_entry.campaign_id == "CAMP-1"

    # Idempotent repeat on (member_id, source_ref)
    dup = earn_points(member_id, "txn-1", 1250, entries=[res.earn_entry], earn_date=d0)
    assert dup.already_recorded is True
    assert dup.points_earned == 12
    assert dup.balance == 12

    # Sub-100 INR earns 0 points and creates no ledger entry
    zero = earn_points(member_id, "txn-2", 99, entries=[res.earn_entry], earn_date=d0)
    assert zero.points_earned == 0
    assert zero.earn_entry is None
    assert zero.balance == 12
