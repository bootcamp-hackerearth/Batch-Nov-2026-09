from datetime import datetime

from app.domain.ledger import LedgerReplay
from app.jobs.base import Job, JobResult
from app.models import PointsLedger


class ExpiryJob(Job):
    """F-07: write an expire entry for every earn entry that has passed expires_at with points left."""
    name = "expiry"

    def __init__(self, session, members, ledger):
        self._session = session
        self._members = members
        self._ledger = ledger

    def run(self, as_of: datetime) -> JobResult:
        member_ids = self._ledger.members_with_expired_earns(as_of.date())
        entries = points = 0
        for member_id in member_ids:
            n, p = self._expire_member(member_id, as_of)
            entries += n
            points += p
        return JobResult(self.name, as_of, {"members_processed": len(member_ids),
                                            "entries_created": entries,
                                            "points_expired": points})

    def _expire_member(self, member_id: str, as_of: datetime):
        try:
            self._members.get(member_id, lock=True)          # same row lock redeem takes
            replay = LedgerReplay(self._ledger.for_member(member_id))
            expired = replay.expired_unspent(as_of)
            for bucket in expired:
                self._ledger.add(PointsLedger(
                    member_id=member_id, entry_type="expire",
                    points=-bucket.remaining,                 # only the part that was NOT redeemed
                    source_ref=bucket.entry_id,               # the earn entry being expired
                    campaign_id=bucket.campaign_id, created_at=as_of))
            self._session.commit()                            # one transaction per member
        except Exception:
            self._session.rollback()
            raise
        return len(expired), sum(b.remaining for b in expired)