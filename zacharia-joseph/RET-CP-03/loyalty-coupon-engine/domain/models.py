from dataclass import dataclass,field
from datetime import datetime,timezone
from typing import Literal,Optional
from uuid import UUID,uuid4

@dataclass
class Member:
    """Loyalty table member model"""
    mobile_hash: str
    email_hash: str
    tier: Literal["Silver", "Gold", "Platinum"] = "Silver"
    member_id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

@dataclass(frozen=True)
class PointsLedger:
    """Append-only points movements table model."""
    member_id: UUID
    entry_type: Literal["earn", "redeem", "expire"]
    points: int
    source_ref: str
    campaign_id: Optional[UUID] = None
    entry_id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None

    def __post_init__(self) -> None:
        if self.entry_type == "earn" and self.points <= 0:
            raise ValueError("Earn entries must have positive points.")
        if self.entry_type in ("redeem", "expire") and self.points >= 0:
            raise ValueError(f"{self.entry_type} entries must have negative points.")
@dataclass
class Coupon:
    """Coupon definitions table model."""
    code: str
    type: Literal["percent_off", "fixed_off", "buy_x_get_y"]
    value: Decimal
    valid_from: date
    valid_to: date
    max_total_uses: int
    per_customer_limit: int = 1
    stackable: bool = False
    campaign_id: Optional[UUID] = None

    def __post_init__(self) -> None:
        if not self.code.strip():
            raise ValueError("Coupon code cannot be empty.")
        if self.type == "percent_off" and not (Decimal("1") <= self.value <= Decimal("50")):
            raise ValueError("percent_off value must be between 1 and 50.")
        if self.type == "fixed_off" and self.value <= Decimal("0"):
            raise ValueError("fixed_off value must be greater than zero.")
        if self.valid_to < self.valid_from:
            raise ValueError("valid_to cannot be earlier than valid_from.")
        if self.max_total_uses <= 0:
            raise ValueError("max_total_uses must be greater than zero.")
        if self.per_customer_limit <= 0:
            raise ValueError("per_customer_limit must be greater than zero.")

@dataclass(frozen=True)
class CouponRedemption:
    """Coupon usage record. Database constraint: UNIQUE(code, txn_id)."""
    code: str
    member_id: UUID
    txn_id: str
    value_applied: Decimal
    id: UUID = field(default_factory=uuid4)
    redeemed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if self.value_applied < Decimal("0"):
            raise ValueError("value_applied cannot be negative.")


@dataclass
class Campaign:
    """Promotional campaign budget tracking model."""
    budget_inr: Decimal
    start_date: date
    end_date: date
    alert_threshold_pct: float = 80.0
    campaign_id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if self.budget_inr <= Decimal("0"):
            raise ValueError("budget_inr must be greater than zero.")
        if not (0 < self.alert_threshold_pct <= 100):
            raise ValueError("alert_threshold_pct must be between 0 and 100.")
        if self.end_date < self.start_date:
            raise ValueError("end_date cannot be earlier than start_date.")