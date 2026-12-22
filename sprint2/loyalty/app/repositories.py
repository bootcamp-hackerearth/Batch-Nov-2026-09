
from collections import defaultdict

from sqlalchemy import select, func, case
from sqlalchemy.orm import aliased

from app.errors import NotFoundError

from app.models import (
    Member,
    PointsLedger,
    Coupon,
    CouponRedemption,
    Campaign,
)

from app.domain.coupon_rules import UsageCounts


class BaseRepository:
    def __init__(self, session):
        self._session = session


# -------------------------
# Member Repository
# -------------------------

class MemberRepository(BaseRepository):

    def get(self, member_id: str, lock: bool = False) -> Member:
        stmt = select(Member).where(Member.member_id == member_id)

        if lock:
            stmt = stmt.with_for_update()

        member = self._session.execute(stmt).scalar_one_or_none()

        if member is None:
            raise NotFoundError("unknown member")

        return member

    def exists(self, member_id: str) -> bool:
        stmt = select(Member.member_id).where(
            Member.member_id == member_id
        )

        return self._session.execute(stmt).first() is not None
        
    def add(self, member: Member) -> None:
        self._session.add(member)
        self._session.flush()

    def mobile_registered(self, mobile_hash: str) -> bool:
        stmt = select(Member.member_id).where(Member.mobile_hash == mobile_hash)
        return self._session.execute(stmt).first() is not None

    def with_earned_points(self, since, until, member_id=None):
        """(Member, points earned in [since, until]) for every member.
        The LEFT JOIN with COALESCE keeps members with no earns, so they can drop back to Silver."""
        earned = (select(PointsLedger.member_id.label("member_id"),
                         func.sum(PointsLedger.points).label("earned"))
                  .where(PointsLedger.entry_type == "earn",
                         PointsLedger.created_at >= since,
                         PointsLedger.created_at <= until)
                  .group_by(PointsLedger.member_id)
                  .subquery())
        stmt = (select(Member, func.coalesce(earned.c.earned, 0))
                .outerjoin(earned, earned.c.member_id == Member.member_id))
        if member_id:
            stmt = stmt.where(Member.member_id == member_id)
        return self._session.execute(stmt).all()

# -------------------------
# Ledger Repository
# -------------------------

class LedgerRepository(BaseRepository):

    def for_member(self, member_id: str):
        stmt = (
            select(PointsLedger)
            .where(PointsLedger.member_id == member_id)
            .order_by(
                PointsLedger.created_at,
                PointsLedger.entry_id
            )
        )

        return self._session.execute(stmt).scalars().all()

    def redeem_exists(self, member_id: str, source_ref: str) -> bool:
        stmt = select(PointsLedger.entry_id).where(
            PointsLedger.member_id == member_id,
            PointsLedger.entry_type == "redeem",
            PointsLedger.source_ref == source_ref
        )

        return self._session.execute(stmt).first() is not None

    def add(self, entry: PointsLedger) -> None:
        self._session.add(entry)

    def find_entry(
        self,
        member_id: str,
        entry_type: str,
        source_ref: str
    ):
        stmt = select(PointsLedger).where(
            PointsLedger.member_id == member_id,
            PointsLedger.entry_type == entry_type,
            PointsLedger.source_ref == source_ref
        )

        return self._session.execute(stmt).scalar_one_or_none()

    def by_member_for_campaign(self, campaign_id: str) -> dict:
        """
        Get the full ledgers of every member who holds points
        from this campaign.

        FIFO needs the whole ledger because redemptions consume
        the oldest points, regardless of their campaign.
        """

        members = (
            select(PointsLedger.member_id)
            .where(PointsLedger.campaign_id == campaign_id)
        )

        stmt = (
            select(PointsLedger)
            .where(PointsLedger.member_id.in_(members))
            .order_by(
                PointsLedger.member_id,
                PointsLedger.created_at,
                PointsLedger.entry_id
            )
        )

        grouped = defaultdict(list)

        for entry in self._session.execute(stmt).scalars():
            grouped[entry.member_id].append(entry)

        return grouped


    def members_with_expired_earns(self, today):
        """Members with an expired earn entry that has no expire entry yet (correlated NOT EXISTS)."""
        expire = aliased(PointsLedger)
        already = (select(expire.entry_id)
                   .where(expire.member_id == PointsLedger.member_id,
                          expire.entry_type == "expire",
                          expire.source_ref == PointsLedger.entry_id)
                   .correlate(PointsLedger))
        stmt = (select(PointsLedger.member_id).distinct()
                .where(PointsLedger.entry_type == "earn",
                       PointsLedger.expires_at < today,
                       ~already.exists()))
        return list(self._session.execute(stmt).scalars())

    def page(self, member_id: str, limit, offset: int):
        """All of a member's ledger entries, newest first, plus the total count."""
        total = self._session.execute(
            select(func.count()).select_from(PointsLedger)
            .where(PointsLedger.member_id == member_id)).scalar_one()
        stmt = (select(PointsLedger)
                .where(PointsLedger.member_id == member_id)
                .order_by(PointsLedger.created_at.desc(), PointsLedger.entry_id))
        if limit is not None:
            stmt = stmt.limit(limit)
        if offset:
            stmt = stmt.offset(offset)
        return self._session.execute(stmt).scalars().all(), total

    def earned_between(self, member_id: str, since, until) -> int:
        stmt = select(func.coalesce(func.sum(PointsLedger.points), 0)).where(
            PointsLedger.member_id == member_id, PointsLedger.entry_type == "earn",
            PointsLedger.created_at >= since, PointsLedger.created_at <= until)
        return int(self._session.execute(stmt).scalar_one())

    def members_with_expired_earns(self, today, member_id=None):
        """Members with an expired earn entry that has no expire entry yet (correlated NOT EXISTS)."""
        expire = aliased(PointsLedger)
        already = (select(expire.entry_id)
                   .where(expire.member_id == PointsLedger.member_id,
                          expire.entry_type == "expire",
                          expire.source_ref == PointsLedger.entry_id)
                   .correlate(PointsLedger))
        stmt = (select(PointsLedger.member_id).distinct()
                .where(PointsLedger.entry_type == "earn",
                       PointsLedger.expires_at < today,
                       ~already.exists()))
        if member_id:
            stmt = stmt.where(PointsLedger.member_id == member_id)
        return list(self._session.execute(stmt).scalars())

# -------------------------
# Coupon Repository
# -------------------------

class CouponRepository(BaseRepository):

    def find(self, code: str, lock: bool = False):
        stmt = select(Coupon).where(Coupon.code == code)

        if lock:
            stmt = stmt.with_for_update()

        return self._session.execute(stmt).scalar_one_or_none()

    def get(self, code: str, lock: bool = False) -> Coupon:
        coupon = self.find(code, lock)

        if coupon is None:
            raise NotFoundError("unknown coupon")

        return coupon

    def find_many(self, codes) -> dict:
        if not codes:
            return {}

        rows = self._session.execute(
            select(Coupon).where(Coupon.code.in_(list(codes)))
        ).scalars()

        return {coupon.code: coupon for coupon in rows}

    def unredeemed_fixed_value(self, campaign_id: str, today):
        """
        Calculate fixed coupon liability:

        fixed coupon value x remaining uses
        """

        codes = (
            select(Coupon.code)
            .where(Coupon.campaign_id == campaign_id)
        )

        used = (
            select(
                CouponRedemption.code.label("code"),
                func.count(CouponRedemption.id).label("used")
            )
            .where(CouponRedemption.code.in_(codes))
            .group_by(CouponRedemption.code)
            .subquery()
        )

        remaining = func.greatest(
            Coupon.max_total_uses - func.coalesce(used.c.used, 0),
            0
        )

        stmt = (
            select(
                func.coalesce(
                    func.sum(Coupon.value * remaining),
                    0
                )
            )
            .select_from(Coupon)
            .outerjoin(used, used.c.code == Coupon.code)
            .where(
                Coupon.campaign_id == campaign_id,
                Coupon.type == "fixed_off",
                Coupon.valid_to >= today
            )
        )

        return self._session.execute(stmt).scalar_one()


# -------------------------
# Redemption Repository
# -------------------------

class RedemptionRepository(BaseRepository):

    def usage(self, code: str, member_id: str) -> UsageCounts:
        """
        Get total coupon usage and per-member usage in one query.
        """

        stmt = select(
            func.count(CouponRedemption.id),
            func.coalesce(
                func.sum(
                    case(
                        (CouponRedemption.member_id == member_id, 1),
                        else_=0
                    )
                ),
                0
            )
        ).where(CouponRedemption.code == code)

        total, mine = self._session.execute(stmt).one()

        return UsageCounts(int(total), int(mine))

    def exists_for_txn(self, code: str, txn_id: str) -> bool:
        stmt = select(CouponRedemption.id).where(
            CouponRedemption.code == code,
            CouponRedemption.txn_id == txn_id
        )

        return self._session.execute(stmt).first() is not None

    def add(self, redemption: CouponRedemption) -> None:
        self._session.add(redemption)

        # Assigns the ID and checks database constraints.
        self._session.flush()


# -------------------------
# Campaign Repository
# -------------------------

class CampaignRepository(BaseRepository):

    def get(self, campaign_id: str) -> Campaign:
        campaign = self._session.get(Campaign, campaign_id)

        if campaign is None:
            raise NotFoundError("unknown campaign")

        return campaign
