"""F-07 Expiry job - creates `expire` entries for points that have expired."""
from datetime import datetime

from domain.ledger import (  # noqa: F401  (calculate_expiry_date re-exported for old imports)
    allocate_ledger,
    as_of,
    calculate_expiry_date,
    is_expired,
)
from models.points_ledger import PointsLedger


def create_expiry_entries(ledger, now=None):
    """
    For every earn entry with expires_at <= now and points still unredeemed,
    return an `expire` entry of -remaining.  Idempotent: once the returned
    entries are appended, running again returns [].
    The ledger itself is not modified.
    """
    now = now or datetime.now()
    buckets = allocate_ledger(as_of(ledger, now))

    entries = []
    for bucket in sorted(buckets.values(), key=lambda b: b["entry"].created_at):
        if bucket["remaining"] > 0 and is_expired(bucket["expires_at"], now):
            entries.append(
                PointsLedger(
                    member_id=bucket["member_id"],
                    entry_type="expire",
                    points=-bucket["remaining"],
                    source_ref=str(bucket["entry"].entry_id),
                    campaign_id=bucket["entry"].campaign_id,
                    created_at=now,
                )
            )
    return entries