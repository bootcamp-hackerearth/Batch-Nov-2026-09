from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID, uuid4


@dataclass
class Member:
    """Loyalty member table model (TDD Section 13)."""
    mobile_hash: str
    email_hash: Optional[str] = None
    tier: Literal["Silver", "Gold", "Platinum"] = "Silver"
    member_id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class PointsLedger:
    """Append-only points movements table model (TDD Section 13)."""
    member_id: UUID
    entry_type: Literal["earn", "redeem", "expire", "reverse"]
    points: int
    source_ref: str
    campaign_id: Optional[str] = None
    entry_id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[date] = None

    def __post_init__(self) -> None:
        if self.entry_type == "earn" and self.points <= 0:
            raise ValueError("Earn entries must have positive points.")
        if self.entry_type in ("redeem", "expire") and self.points >= 0:
            raise ValueError(f"{self.entry_type} entries must have negative points.")


@dataclass
class Coupon:
    """Coupon definitions table model (TDD Section 13)."""
    code: str
    type: Literal["percent_off", "fixed_off", "buy_x_get_y"]
    value: Decimal
    valid_from: date
    valid_to: date
    max_total_uses: int
    per_customer_limit: int = 1
    stackable: bool = False
    campaign_id: Optional[str] = None


@dataclass(frozen=True)
class CouponRedemption:
    """Coupon usage table model; UNIQUE(code, txn_id) enforced in DB (TDD Section 13)."""
    code: str
    member_id: UUID
    txn_id: UUID
    value_applied: Decimal
    id: UUID = field(default_factory=uuid4)
    redeemed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Campaign:
    """Budget tracking table model (TDD Section 13)."""
    campaign_id: str
    budget_inr: Decimal
    start_date: date
    end_date: date
    alert_threshold_pct: int = 80