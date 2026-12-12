"""Coupon redemption model for RET-CP-03."""

from datetime import datetime, timezone
from uuid import uuid4

from loyalty.exceptions import DuplicateTransactionError


class CouponRedemption:
    """Represents a coupon usage record."""

    def __init__(
        self,
        id,
        code,
        member_id,
        txn_id,
        value_applied,
        redeemed_at=None
    ):
        self.id = id
        self.code = code
        self.member_id = member_id
        self.txn_id = txn_id
        self.value_applied = value_applied

        if redeemed_at is None:
            self.redeemed_at = datetime.now(timezone.utc)
        else:
            self.redeemed_at = redeemed_at

    def unique_key(self):
        return (self.code, self.txn_id)

    @classmethod
    def create(
        cls,
        code: str,
        member_id: str,
        txn_id: str,
        value_applied: float
    ) -> "CouponRedemption":

        if not code.strip():
            raise ValueError("Coupon code is required")

        if not member_id.strip():
            raise ValueError("Member ID is required")

        if not txn_id.strip():
            raise ValueError("Transaction ID is required")

        if value_applied < 0:
            raise ValueError("Discount cannot be negative")

        return cls(
            id=str(uuid4()),
            code=code,
            member_id=member_id,
            txn_id=txn_id,
            value_applied=value_applied
        )

    def __str__(self) -> str:

        return (
            f"Coupon: {self.code}, "
            f"Member: {self.member_id}, "
            f"Discount: Rs. {self.value_applied}"
        )

    def __repr__(self) -> str:

        return (
            f"CouponRedemption(id={self.id!r}, "
            f"code={self.code!r})"
        )


class CouponRedemptionStore:
    """Maintain coupon usage records in memory."""

    def __init__(self):
        self.records = {}

    def add(self, redemption):

        key = redemption.unique_key()

        if key in self.records:
            raise DuplicateTransactionError(
                "Coupon already redeemed for this transaction"
            )

        self.records[key] = redemption

    def get_all(self):

        return list(self.records.values())

    def total_uses(self, code: str) -> int:

        return sum(
            1
            for record in self.records.values()
            if record.code == code
        )

    def member_uses(
        self,
        code: str,
        member_id: str
    ) -> int:

        return sum(
            1
            for record in self.records.values()
            if record.code == code
            and record.member_id == member_id
        )

    def validate(
        self,
        coupon,
        member_id: str,
        basket_total: float,
        today,
        stacking_allowed: bool = True,
        cheapest_unit_price: float = 0,
        free_units: int = 0
    ) -> dict:

        from loyalty.domain.coupons import validate_coupon

        return validate_coupon(
            coupon,
            basket_total,
            today,
            total_uses=self.total_uses(coupon.code),
            member_uses=self.member_uses(
                coupon.code,
                member_id
            ),
            stacking_allowed=stacking_allowed,
            cheapest_unit_price=cheapest_unit_price,
            free_units=free_units
        )

    def redeem(
        self,
        coupon,
        member_id: str,
        txn_id: str,
        basket_total: float,
        today,
        stacking_allowed: bool = True,
        cheapest_unit_price: float = 0,
        free_units: int = 0
    ) -> dict:

        if (coupon.code, txn_id) in self.records:
            return {
                "valid": False,
                "discount_inr": 0,
                "reason": "already used on this transaction"
            }

        result = self.validate(
            coupon,
            member_id,
            basket_total,
            today,
            stacking_allowed,
            cheapest_unit_price,
            free_units
        )

        if not result["valid"]:
            return result

        redemption = CouponRedemption.create(
            coupon.code,
            member_id,
            txn_id,
            result["discount_inr"]
        )

        self.add(redemption)

        return {
            **result,
            "redemption_id": redemption.id
        }