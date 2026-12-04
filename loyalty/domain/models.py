
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID


# Loyalty member
@dataclass
class Member:
    member_id: UUID
    mobile_hash: str
    email_hash: Optional[str] = None
    tier: str = "Silver"
    created_at: datetime = field(default_factory=datetime.now)


# Append-only points movements
@dataclass(frozen=True)
class PointsLedger:
    entry_id: UUID
    member_id: UUID
    entry_type: str
    points: int
    source_ref: str
    campaign_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[date] = None


# Coupon definition
@dataclass
class Coupon:
    code: str
    type: str
    value: Decimal
    valid_from: date
    valid_to: date
    max_total_uses: int
    campaign_id: str
    per_customer_limit: int = 1
    stackable: bool = False
    buy_x: Optional[int] = None
    get_y: Optional[int] = None


# Coupon usage record
@dataclass
class CouponRedemption:
    id: UUID
    code: str
    member_id: UUID
    txn_id: UUID
    value_applied: Decimal
    redeemed_at: datetime


# Campaign budget tracking
@dataclass
class Campaign:
    campaign_id: str
    budget_inr: Decimal
    alert_threshold_pct: int
    start_date: date
    end_date: date
