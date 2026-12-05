from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from domain.models import PointsLedger
from domain.redeem import (
    DuplicateRedemptionError,
    InsufficientBalanceError,
    InvalidRedemptionError,
    get_balance,
    redeem_points_fifo,
)


def test_redeem_t02_and_fifo_allocations():
    m = uuid4()
    d0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    e1 = PointsLedger(
        member_id=m, entry_type="earn", points=150, source_ref="t1",
        created_at=d0, expires_at=d0.date() + timedelta(days=365),
    )
    e2 = PointsLedger(
        member_id=m, entry_type="earn", points=350, source_ref="t2",
        created_at=d0 + timedelta(days=1), expires_at=d0.date() + timedelta(days=366),
    )

    res = redeem_points_fifo(m, 200, "r-1", [e1, e2], as_of_date=date(2026, 2, 1))
    assert res.inr_value == Decimal("50.00")
    assert res.balance == 300
    assert res.redeem_entry.points == -200
    assert res.allocations == ((e1.entry_id, 150), (e2.entry_id, 50))


def test_redeem_validation_errors_and_duplicate_txn():
    m = uuid4()
    d0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    e = PointsLedger(
        member_id=m, entry_type="earn", points=500, source_ref="t1",
        created_at=d0, expires_at=d0.date() + timedelta(days=365),
    )

    for invalid in (0, 50, 199, 225, True):
        with pytest.raises(InvalidRedemptionError):
            redeem_points_fifo(m, invalid, "r-bad", [e], as_of_date=date(2026, 2, 1))

    with pytest.raises(InsufficientBalanceError):
        redeem_points_fifo(m, 600, "r-over", [e], as_of_date=date(2026, 2, 1))

    first = redeem_points_fifo(m, 200, "txn-1", [e], as_of_date=date(2026, 2, 1))
    with pytest.raises(DuplicateRedemptionError):
        redeem_points_fifo(m, 200, "txn-1", [e, first.redeem_entry], as_of_date=date(2026, 2, 1))


def test_get_balance_expiry_reverse_and_non_negative():
    m = uuid4()
    d0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    e1 = PointsLedger(
        member_id=m, entry_type="earn", points=150, source_ref="t1",
        created_at=d0, expires_at=d0.date() + timedelta(days=365),
    )
    e2 = PointsLedger(
        member_id=m, entry_type="earn", points=350, source_ref="t2",
        created_at=d0 + timedelta(days=1), expires_at=d0.date() + timedelta(days=366),
    )
    r_prev = PointsLedger(
        member_id=m, entry_type="redeem", points=-200, source_ref="r-prev",
        created_at=d0 + timedelta(days=2),
    )
    rev_pos = PointsLedger(
        member_id=m, entry_type="reverse", points=100, source_ref="r-prev",
        created_at=d0 + timedelta(days=3),
    )
    assert get_balance(m, [e1, e2, r_prev, rev_pos], as_of_date=date(2026, 2, 1)) == 400
    # After e1 expires on day 366 (e1 had 150, consumed by r_prev and partly restored by rev_pos)
    assert get_balance(m, [e1, e2, r_prev, rev_pos], as_of_date=d0.date() + timedelta(days=366)) == 350

    # Balance never goes below zero (R-03)
    over_debit = PointsLedger(member_id=m, entry_type="redeem", points=-1000, source_ref="over", created_at=d0 + timedelta(days=4))
    assert get_balance(m, [e1, over_debit], as_of_date=date(2026, 2, 1)) == 0
