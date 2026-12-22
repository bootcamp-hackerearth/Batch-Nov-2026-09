from collections import Counter
from datetime import datetime, time, timedelta

from flask import current_app

from app.clock import SystemClock
from app.domain.tiers import TierPolicy
from app.extensions import db
from app.repositories import LedgerRepository, MemberRepository


class TierService:
    def __init__(self, session, members, ledger, policy, clock, window_days):
        self._session = session
        self._members = members
        self._ledger = ledger
        self._policy = policy
        self._clock = clock
        self._window_days = window_days

    def calculate(self, member_id: str) -> dict:
        """Read-only: what tier this member should have right now."""
        now = self._clock.now()
        member = self._members.get(member_id)                          # 404 if unknown
        earned = self._ledger.earned_between(member_id, now - timedelta(days=self._window_days), now)
        calculated = self._policy.tier_for(earned)
        upcoming = self._policy.next_tier(earned)
        return {
            "member_id": member_id,
            "stored_tier": member.tier,
            "calculated_tier": calculated.value,
            "up_to_date": member.tier == calculated.value,
            "points_earned_12m": earned,
            "next_tier": {"tier": upcoming[0].value, "points_needed": upcoming[1]} if upcoming else None,
        }

    def recalculate(self, as_of=None, member_id=None) -> dict:
        """Writes the calculated tier for one member or for everyone."""
        moment = datetime.combine(as_of, time.max) if as_of else self._clock.now()
        since = moment - timedelta(days=self._window_days)
        if member_id:
            self._members.get(member_id)                               # 404 if unknown

        rows = self._members.with_earned_points(since, moment, member_id)
        changes, changed = Counter(), []
        try:
            for member, earned in rows:
                new_tier = self._policy.tier_for(int(earned)).value
                if member.tier != new_tier:
                    changes[f"{member.tier}->{new_tier}"] += 1
                    changed.append({"member_id": member.member_id, "from": member.tier,
                                    "to": new_tier, "points_earned_12m": int(earned)})
                    member.tier = new_tier
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return {"as_of": moment.date().isoformat(), "members_processed": len(rows),
                "tiers_changed": len(changed), "changes": dict(changes), "members": changed}


def build_tier_service() -> TierService:
    cfg = current_app.config
    return TierService(
        session=db.session,
        members=MemberRepository(db.session),
        ledger=LedgerRepository(db.session),
        policy=TierPolicy(cfg["GOLD_THRESHOLD"], cfg["PLATINUM_THRESHOLD"]),
        clock=SystemClock(),
        window_days=cfg["TIER_WINDOW_DAYS"],
    )