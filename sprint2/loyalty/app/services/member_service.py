from sqlalchemy.exc import IntegrityError

from app.errors import ConflictError
from app.extensions import db
from app.models import Member
from app.repositories import LedgerRepository, MemberRepository

_ALREADY_REGISTERED = "member already registered"


class MemberService:
    def __init__(self, session, members, ledger):
        self._session = session
        self._members = members
        self._ledger = ledger

    def register(self, mobile_hash: str, email_hash) -> dict:
        if self._members.mobile_registered(mobile_hash):                  # duplicate mobile
            raise ConflictError(_ALREADY_REGISTERED)

        member = Member(mobile_hash=mobile_hash, email_hash=email_hash)   # UUID and Silver come from the model
        try:
            self._members.add(member)
            self._session.commit()
        except IntegrityError:               # the same mobile arrived twice at the same moment
            self._session.rollback()
            raise ConflictError(_ALREADY_REGISTERED)
        except Exception:
            self._session.rollback()
            raise
        return self._summary(member)

    def details(self, member_id: str) -> dict:
        return self._summary(self._members.get(member_id))                # 404 if unknown

    def ledger(self, member_id: str, query) -> dict:
        self._members.get(member_id)                                      # 404 if unknown
        entries, total = self._ledger.page(member_id, query.limit, query.offset)
        return {"member_id": member_id, "total": total,
                "limit": query.limit, "offset": query.offset,
                "entries": [self._entry(e) for e in entries]}

    @staticmethod
    def _summary(member) -> dict:
        return {"member_id": member.member_id,
                "tier": member.tier,
                "registered_at": member.created_at.isoformat()}

    @staticmethod
    def _entry(e) -> dict:
        return {"entry_id": e.entry_id,
                "entry_type": e.entry_type,                               # earn, redeem, expire, reverse
                "direction": "credit" if e.points > 0 else "debit",
                "points": e.points,
                "source_ref": e.source_ref,
                "campaign_id": e.campaign_id,
                "created_at": e.created_at.isoformat(),
                "expires_at": e.expires_at.isoformat() if e.expires_at else None}


def build_member_service() -> MemberService:
    return MemberService(db.session, MemberRepository(db.session), LedgerRepository(db.session))