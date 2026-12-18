
from decimal import Decimal, ROUND_HALF_UP

from flask import current_app
from sqlalchemy.exc import IntegrityError

from app.clock import SystemClock
from app.domain.ledger import LedgerReplay
from app.domain.rules import (
    MinimumPointsRule,
    MultipleOfRule,
    RedemptionPolicy,
)
from app.domain.earning import (
    EarnResult,
    ExpiryPolicy,
    PointsCalculator,
)
from app.errors import (
    InsufficientBalanceError,
    StackingNotAllowedError,
)
from app.extensions import db
from app.models import PointsLedger
from app.repositories import (
    LedgerRepository,
    MemberRepository,
    CampaignRepository,
)


_STACKING_MSG = (
    "stacking not allowed: only one points redemption per transaction"
)


class LoyaltyService:
    """Use cases for loyalty points. All collaborators are injected."""

    def __init__(
        self,
        session,
        members,
        campaigns,
        ledger,
        policy,
        clock,
        point_value_inr,
        calculator,
        expiry,
        expiring_days=30,
    ):
        self._session = session
        self._members = members
        self._campaigns = campaigns
        self._ledger = ledger
        self._policy = policy
        self._clock = clock
        self._point_value = Decimal(str(point_value_inr))
        self._calculator = calculator
        self._expiry = expiry
        self._expiring_days = expiring_days

    # --------------------------------
    # 1. REDEEM POINTS
    # --------------------------------

    def redeem(self, member_id: str, points: int, source_ref: str) -> dict:

        self._policy.validate(points)

        now = self._clock.now()

        try:
            self._members.get(member_id, lock=True)

            self._assert_single_redemption(member_id, source_ref)

            replay = LedgerReplay(
                self._ledger.for_member(member_id)
            )

            available = replay.available(now)

            if points > available:
                raise InsufficientBalanceError(
                    f"insufficient balance: available {available}",
                    {
                        "available": available,
                        "requested": points,
                    },
                )

            self._ledger.add(
                PointsLedger(
                    member_id=member_id,
                    entry_type="redeem",
                    points=-points,
                    source_ref=source_ref,
                    created_at=now,
                )
            )

            self._session.commit()

        except IntegrityError:
            self._session.rollback()
            raise StackingNotAllowedError(_STACKING_MSG)

        except Exception:
            self._session.rollback()
            raise

        return {
            "inr_value": float(self._to_inr(points)),
            "balance": available - points,
        }

    # --------------------------------
    # 2. GET BALANCE
    # --------------------------------

    def balance(self, member_id: str) -> dict:

        now = self._clock.now()

        member = self._members.get(member_id)

        replay = LedgerReplay(
            self._ledger.for_member(member_id)
        )

        return {
            "balance": replay.available(now),
            "tier": member.tier,
            "expiring_30d": replay.expiring(
                now,
                self._expiring_days,
            ),
        }

    # --------------------------------
    # 3. EARN POINTS
    # --------------------------------

    def earn(
        self,
        member_id,
        source_ref,
        net_amount,
        campaign_id=None,
    ) -> EarnResult:

        points = self._calculator.points_for(net_amount)

        self._members.get(member_id)

        if campaign_id is not None:
            self._campaigns.get(campaign_id)

        now = self._clock.now()

        # Check whether this transaction was already processed.
        existing = self._ledger.find_entry(
            member_id,
            "earn",
            source_ref,
        )

        if existing is not None:
            return EarnResult(
                existing.points,
                self._balance_of(member_id, now),
                created=False,
            )

        # No ledger entry for zero-point transactions.
        if points == 0:
            return EarnResult(
                0,
                self._balance_of(member_id, now),
                created=False,
            )

        try:
            self._ledger.add(
                PointsLedger(
                    member_id=member_id,
                    entry_type="earn",
                    points=points,
                    source_ref=source_ref,
                    campaign_id=campaign_id,
                    created_at=now,
                    expires_at=self._expiry.expires_on(now.date()),
                )
            )

            self._session.commit()

        except IntegrityError:

            self._session.rollback()

            # Another request may have inserted the same transaction.
            existing = self._ledger.find_entry(
                member_id,
                "earn",
                source_ref,
            )

            if existing is None:
                raise

            return EarnResult(
                existing.points,
                self._balance_of(member_id, now),
                created=False,
            )

        except Exception:
            self._session.rollback()
            raise

        return EarnResult(
            points,
            self._balance_of(member_id, now),
            created=True,
        )

    # --------------------------------
    # 4. PRIVATE HELPER METHODS
    # --------------------------------

    def _assert_single_redemption(self, member_id, source_ref):

        if self._ledger.redeem_exists(member_id, source_ref):
            raise StackingNotAllowedError(_STACKING_MSG)

    def _to_inr(self, points: int) -> Decimal:

        return (
            Decimal(points) * self._point_value
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    def _balance_of(self, member_id, now) -> int:

        replay = LedgerReplay(
            self._ledger.for_member(member_id)
        )

        return replay.available(now)


# --------------------------------
# 5. SERVICE FACTORY
# --------------------------------

def build_loyalty_service() -> LoyaltyService:

    cfg = current_app.config

    policy = RedemptionPolicy([
        MinimumPointsRule(cfg["MIN_REDEEM_POINTS"]),
        MultipleOfRule(cfg["REDEEM_MULTIPLE"]),
    ])

    return LoyaltyService(
        session=db.session,
        members=MemberRepository(db.session),
        campaigns=CampaignRepository(db.session),
        ledger=LedgerRepository(db.session),
        policy=policy,
        clock=SystemClock(),
        point_value_inr=cfg["POINT_VALUE_INR"],
        calculator=PointsCalculator(
            cfg["POINTS_PER_100_INR"]
        ),
        expiry=ExpiryPolicy(cfg["EXPIRY_DAYS"]),
    )
