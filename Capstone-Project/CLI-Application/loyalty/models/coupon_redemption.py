
"""Coupon redemption model for RET-CP-03."""

from datetime import datetime, timezone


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
        """Return the composite uniqueness key."""

        return (self.code, self.txn_id)


class CouponRedemptionStore:
    """Maintain unique coupon usage records in memory."""

    def __init__(self):
        self.records = {}

    def add(self, redemption):
        """Add a redemption and reject duplicate keys."""

        key = redemption.unique_key()

        if key in self.records:
            raise ValueError(
                "Coupon already redeemed for this transaction"
            )

        self.records[key] = redemption

    def get_all(self):
        """Return all recorded coupon redemptions."""

        return list(self.records.values())
