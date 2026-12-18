from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Iterable, Optional, Tuple


class Reason(str, Enum):
    EXPIRED = "expired"
    EXHAUSTED = "exhausted"
    LIMIT_REACHED = "limit reached"
    STACKING = "stacking not allowed"
    UNKNOWN_COUPON = "unknown coupon"
    UNKNOWN_MEMBER = "unknown member"


@dataclass(frozen=True)
class UsageCounts:
    total: int        # redemptions of this coupon by everyone
    by_member: int    # redemptions of this coupon by this member


@dataclass(frozen=True)
class CouponContext:
    coupon: object
    member_id: str
    today: date
    usage: UsageCounts
    applied: Tuple = ()          # other coupons already on the basket


class CouponRule(ABC):
    @abstractmethod
    def evaluate(self, ctx: CouponContext) -> Optional[Reason]:
        """Return a Reason if the rule is violated, otherwise None."""


class ValidityWindowRule(CouponRule):
    def evaluate(self, ctx):                       # R-06: both ends inclusive
        if ctx.today < ctx.coupon.valid_from or ctx.today > ctx.coupon.valid_to:
            return Reason.EXPIRED


class TotalUsesRule(CouponRule):
    def evaluate(self, ctx):
        if ctx.usage.total >= ctx.coupon.max_total_uses:
            return Reason.EXHAUSTED


class PerCustomerLimitRule(CouponRule):
    def evaluate(self, ctx):
        if ctx.usage.by_member >= ctx.coupon.per_customer_limit:
            return Reason.LIMIT_REACHED


class StackingRule(CouponRule):
    def evaluate(self, ctx):                       # R-05
        combo = list(ctx.applied) + [ctx.coupon]
        codes = [c.code for c in combo]
        if len(codes) != len(set(codes)):          # same coupon twice
            return Reason.STACKING
        if sum(1 for c in combo if not c.stackable) > 1:
            return Reason.STACKING


class RuleChain:
    """Runs rules in order and stops at the first violation."""

    def __init__(self, rules: Iterable[CouponRule]):
        self._rules = list(rules)

    def first_violation(self, ctx: CouponContext) -> Optional[Reason]:
        for rule in self._rules:
            reason = rule.evaluate(ctx)
            if reason is not None:
                return reason
        return None


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    discount_inr: Decimal
    reason: Optional[Reason] = None

    @classmethod
    def accepted(cls, discount: Decimal):
        return cls(True, discount, None)

    @classmethod
    def rejected(cls, reason: Reason):
        return cls(False, Decimal("0.00"), reason)

    def to_dict(self):
        return {"valid": self.valid,
                "discount_inr": float(self.discount_inr),
                "reason": self.reason.value if self.reason else None}