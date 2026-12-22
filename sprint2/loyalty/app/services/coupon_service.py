
from flask import current_app  # noqa: F401  (kept for future config use)

from app.clock import SystemClock
from app.domain.coupon_rules import (
    CouponContext, PerCustomerLimitRule, Reason, RuleChain, StackingRule,
    TotalUsesRule, ValidationResult, ValidityWindowRule,
)
from app.domain.discounts import DiscountStrategyFactory
from app.errors import ConflictError, UnprocessableError
from app.extensions import db
from app.models import CouponRedemption
from app.repositories import CouponRepository, MemberRepository, RedemptionRepository
from sqlalchemy.exc import IntegrityError

_DUPLICATE_TXN = "already used on this transaction"


class CouponService:
    """Use cases for coupons. All collaborators are injected."""

    def __init__(self, session, members, coupons, redemptions,
                 validation_rules: RuleChain, redemption_rules: RuleChain, clock):
        self._session = session
        self._members = members
        self._coupons = coupons
        self._redemptions = redemptions
        self._validation_rules = validation_rules
        self._redemption_rules = redemption_rules
        self._clock = clock

    # ----- POST /coupons/validate (read-only, never raises for a business rejection) -----
    def validate(self, req) -> ValidationResult:
        coupon = self._coupons.find(req.code)
        if coupon is None:
            return ValidationResult.rejected(Reason.UNKNOWN_COUPON)
        if not self._members.exists(req.member_id):
            return ValidationResult.rejected(Reason.UNKNOWN_MEMBER)

        ctx = CouponContext(
            coupon=coupon,
            member_id=req.member_id,
            today=self._clock.now().date(),
            usage=self._redemptions.usage(coupon.code, req.member_id),
            applied=tuple(self._load_applied(req.other_coupons)),
        )
        violated = self._validation_rules.first_violation(ctx)
        if violated:
            return ValidationResult.rejected(violated)

        discount = DiscountStrategyFactory.for_coupon(coupon).calculate(coupon, req.basket)
        return ValidationResult.accepted(discount)

    # ----- POST /coupons/redeem (transactional) -----
    def redeem(self, req) -> dict:
        now = self._clock.now()

        try:
            # Lock coupon row to prevent concurrent limit violations
            coupon = self._coupons.get(req.code, lock=True)

            self._members.get(req.member_id)

            # Check duplicate transaction
            if self._redemptions.exists_for_txn(
                coupon.code,
                req.txn_id
            ):
                raise ConflictError(_DUPLICATE_TXN)

            # Build context INCLUDING applied coupons
            ctx = CouponContext(
                coupon=coupon,
                member_id=req.member_id,
                today=now.date(),
                usage=self._redemptions.usage(
                    coupon.code,
                    req.member_id
                ),
                applied=tuple(
                    self._load_applied(req.other_coupons)
                )
            )

            # Check redemption rules
            violated = self._redemption_rules.first_violation(ctx)

            if violated:
                raise ConflictError(
                    violated.value,
                    {"reason": violated.value}
                )

            # Save redemption
            redemption = CouponRedemption(
                code=coupon.code,
                member_id=req.member_id,
                txn_id=req.txn_id,
                value_applied=req.discount_inr,
                redeemed_at=now
            )

            self._redemptions.add(redemption)

            redemption_id = redemption.id

            self._session.commit()

        except IntegrityError:
            self._session.rollback()
            raise ConflictError(_DUPLICATE_TXN)

        except Exception:
            self._session.rollback()
            raise

        return {"redemption_id": redemption_id}

    # ----- helpers -----
    def _load_applied(self, codes):
        found = self._coupons.find_many(set(codes))
        missing = sorted(set(codes) - found.keys())
        if missing:
            raise UnprocessableError("invalid request body",
                                     {"other_coupons": f"unknown code(s): {', '.join(missing)}"})
        return [found[c] for c in codes]              # keeps duplicates so stacking can catch them


def build_coupon_service() -> CouponService:
    usage_rules = [ValidityWindowRule(), TotalUsesRule(), PerCustomerLimitRule()]
    return CouponService(
        session=db.session,
        members=MemberRepository(db.session),
        coupons=CouponRepository(db.session),
        redemptions=RedemptionRepository(db.session),
        validation_rules=RuleChain(usage_rules + [StackingRule()]),   # TDD order: expired, exhausted, limit, stacking
        redemption_rules=RuleChain(usage_rules + [StackingRule()]),
        clock=SystemClock(),
    )
