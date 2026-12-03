"""F-07: Points expiry job (R-03)."""

from datetime import date, datetime, time, timedelta, timezone
from typing import Optional, Sequence
from uuid import UUID

from domain.models import PointsLedger
from domain.redeem import _simulate_earn_buckets

IST = timezone(timedelta(hours=5, minutes=30))
EXPIRY_RUN_TIME_IST = time(0, 30)


def create_expiry_entries(
    entries: Sequence[PointsLedger],
    as_of_date: Optional[date] = None,
) -> list[PointsLedger]:
    """F-07: Create expire entries for unredeemed earn entries whose expires_at has passed."""
    run_date = as_of_date or datetime.now(IST).date()
    run_timestamp = datetime.combine(run_date, EXPIRY_RUN_TIME_IST, tzinfo=IST)

    member_ids: list[UUID] = list(dict.fromkeys(e.member_id for e in entries))
    expire_entries: list[PointsLedger] = []

    for member_id in member_ids:
        for bucket in _simulate_earn_buckets(member_id, entries):
            if (
                bucket.remaining > 0
                and bucket.entry.expires_at is not None
                and bucket.entry.expires_at < run_date
            ):
                expire_entries.append(
                    PointsLedger(
                        member_id=member_id,
                        entry_type="expire",
                        points=-bucket.remaining,
                        source_ref=str(bucket.entry.entry_id),
                        campaign_id=bucket.entry.campaign_id,
                        created_at=run_timestamp,
                    )
                )

    return expire_entries
