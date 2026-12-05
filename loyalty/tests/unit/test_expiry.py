from datetime import datetime, timedelta, timezone
from uuid import uuid4

from domain.expiry import EXPIRY_RUN_TIME_IST, create_expiry_entries
from domain.models import PointsLedger
from domain.redeem import get_balance


def test_expiry_job_t06_and_partial_redemption():
    m1, m2 = uuid4(), uuid4()
    d0 = datetime(2026, 1, 1, tzinfo=timezone.utc)

    e1 = PointsLedger(
        member_id=m1, entry_type="earn", points=100, source_ref="t1",
        created_at=d0, expires_at=d0.date() + timedelta(days=365),
    )
    e2 = PointsLedger(
        member_id=m2, entry_type="earn", points=300, source_ref="t2",
        created_at=d0, expires_at=d0.date() + timedelta(days=365),
    )
    r2 = PointsLedger(
        member_id=m2, entry_type="redeem", points=-200, source_ref="r2",
        created_at=d0 + timedelta(days=5),
    )

    # On day 365, expires_at has not passed yet
    assert create_expiry_entries([e1, e2, r2], as_of_date=d0.date() + timedelta(days=365)) == []

    # On day 366 (T-06), unredeemed points expire at 00:30 IST
    day_366 = d0.date() + timedelta(days=366)
    exp = create_expiry_entries([e1, e2, r2], as_of_date=day_366)
    assert len(exp) == 2
    assert exp[0].entry_type == "expire"
    assert exp[0].points == -100
    assert exp[0].created_at.timetz().replace(tzinfo=None) == EXPIRY_RUN_TIME_IST
    assert exp[1].points == -100

    # Balance is 0 and re-running expiry job creates no duplicates
    all_entries = [e1, e2, r2, *exp]
    assert get_balance(m1, all_entries, as_of_date=day_366) == 0
    assert get_balance(m2, all_entries, as_of_date=day_366) == 0
    assert create_expiry_entries(all_entries, as_of_date=day_366) == []
