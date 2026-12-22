from app.clock import SystemClock
from app.domain.expiry import ExpiryCalculator
from app.extensions import db
from app.models import PointsLedger
from app.repositories import LedgerRepository, MemberRepository


class ExpiryService:
    def __init__(self, session, members, ledger, calculator, clock):
        self._session = session
        self._members = members
        self._ledger = ledger
        self._calculator = calculator
        self._clock = clock

    def expire(self, as_of=None, member_id=None) -> dict:
        today = as_of or self._clock.now().date()
        if member_id:
            self._members.get(member_id)                                # 404 if unknown

        candidates = self._ledger.members_with_expired_earns(today, member_id)
        expired_by_member, entries_created = {}, 0
        for candidate in candidates:
            points, count = self._expire_member(candidate, today)
            if points:
                expired_by_member[candidate] = points
                entries_created += count
        return {"as_of": today.isoformat(),
                "members_processed": len(candidates),
                "entries_created": entries_created,
                "points_expired": sum(expired_by_member.values()),
                "members": expired_by_member}                           # member_id -> points expired

    def _expire_member(self, member_id: str, today):
        try:
            self._members.get(member_id, lock=True)       # same row lock that redeem takes
            records = self._calculator.calculate(self._ledger.for_member(member_id), today)
            for record in records:
                self._ledger.add(PointsLedger(
                    member_id=record.member_id, entry_type="expire",
                    points=-record.points,                # only what was not redeemed
                    source_ref=record.source_ref,         # the earn entry being expired
                    campaign_id=record.campaign_id))
            self._session.commit()                        # one transaction per member
        except Exception:
            self._session.rollback()
            raise
        return sum(r.points for r in records), len(records)


def build_expiry_service() -> ExpiryService:
    return ExpiryService(
        session=db.session,
        members=MemberRepository(db.session),
        ledger=LedgerRepository(db.session),
        calculator=ExpiryCalculator(),
        clock=SystemClock(),
    )