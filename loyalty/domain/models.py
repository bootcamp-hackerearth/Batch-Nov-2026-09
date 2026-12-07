from dataclasses import FrozenInstanceError
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID


# Loyalty member
class Member:
    def __init__(
        self,
        member_id: UUID,
        mobile_hash: str,
        email_hash: Optional[str] = None,
        tier: str = "Silver",
        created_at: Optional[datetime] = None
    ):
        self.member_id = member_id
        self.mobile_hash = mobile_hash
        self.email_hash = email_hash
        self.tier = tier
        self.created_at = created_at if created_at is not None else datetime.now()


# Append-only points movements
class PointsLedger:
    def __init__(
        self,
        entry_id: UUID,
        member_id: UUID,
        entry_type: str,
        points: int,
        source_ref: str,
        campaign_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
        expires_at: Optional[date] = None
    ):
        object.__setattr__(self, "entry_id", entry_id)
        object.__setattr__(self, "member_id", member_id)
        object.__setattr__(self, "entry_type", entry_type)
        object.__setattr__(self, "points", points)
        object.__setattr__(self, "source_ref", source_ref)
        object.__setattr__(self, "campaign_id", campaign_id)
        object.__setattr__(
            self,
            "created_at",
            created_at if created_at is not None else datetime.now()
        )
        object.__setattr__(self, "expires_at", expires_at)

        object.__setattr__(self, "_frozen", True)

    def __setattr__(self, name, value):
        if getattr(self, "_frozen", False):
            raise FrozenInstanceError(
                f"cannot assign to field '{name}'"
            )

        object.__setattr__(self, name, value)



# Coupon definition
class Coupon:
    def __init__(
        self,
        code: str,
        type: str,
        value: Decimal,
        valid_from: date,
        valid_to: date,
        max_total_uses: int,
        campaign_id: str,
        per_customer_limit: int = 1,
        stackable: bool = False,
        buy_x: Optional[int] = None,
        get_y: Optional[int] = None
    ):
        self.code = code
        self.type = type
        self.value = value
        self.valid_from = valid_from
        self.valid_to = valid_to
        self.max_total_uses = max_total_uses
        self.campaign_id = campaign_id
        self.per_customer_limit = per_customer_limit
        self.stackable = stackable
        self.buy_x = buy_x
        self.get_y = get_y


# Coupon usage record
class CouponRedemption:
    def __init__(
        self,
        id: UUID,
        code: str,
        member_id: UUID,
        txn_id: UUID,
        value_applied: Decimal,
        redeemed_at: datetime
    ):
        self.id = id
        self.code = code
        self.member_id = member_id
        self.txn_id = txn_id
        self.value_applied = value_applied
        self.redeemed_at = redeemed_at


# Campaign budget tracking
class Campaign:
    def __init__(
        self,
        campaign_id: str,
        budget_inr: Decimal,
        alert_threshold_pct: int,
        start_date: date,
        end_date: date
    ):
        self.campaign_id = campaign_id
        self.budget_inr = budget_inr
        self.alert_threshold_pct = alert_threshold_pct
        self.start_date = start_date
        self.end_date = end_date
