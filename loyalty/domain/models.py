"""Domain models for loyalty database tables (TDD Section 13)."""

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import ClassVar, Literal, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from config import ALERT_THRESHOLD_PCT


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Member(BaseModel):
    """Table 'member': Loyalty member."""

    member_id: UUID = Field(default_factory=uuid4)
    mobile_hash: str = Field(..., min_length=1)
    email_hash: Optional[str] = None
    tier: Literal["Silver", "Gold", "Platinum"] = "Silver"
    created_at: datetime = Field(default_factory=_utc_now)


class PointsLedger(BaseModel):
    """Table 'points_ledger': Append-only points movements."""

    model_config = ConfigDict(frozen=True)

    entry_id: UUID = Field(default_factory=uuid4)
    member_id: UUID
    entry_type: Literal["earn", "redeem", "expire", "reverse"]
    points: int
    source_ref: str = Field(..., min_length=1)
    campaign_id: Optional[str] = None
    created_at: datetime = Field(default_factory=_utc_now)
    expires_at: Optional[date] = None

    @model_validator(mode="after")
    def _validate_entry_rules(self) -> "PointsLedger":
        if self.entry_type == "earn":
            if self.points <= 0:
                raise ValueError("points must be positive for earn entries")
            if self.expires_at is None:
                raise ValueError("expires_at must be set on earn entries")
        elif self.entry_type in ("redeem", "expire"):
            if self.points >= 0:
                raise ValueError(f"points must be negative for {self.entry_type} entries")
            if self.expires_at is not None:
                raise ValueError("expires_at is set on earn entries only")
        elif self.entry_type == "reverse":
            if self.expires_at is not None:
                raise ValueError("expires_at is set on earn entries only")
        return self


class Coupon(BaseModel):
    """Table 'coupon': Coupon definitions."""

    code: str = Field(..., min_length=1)
    type: Literal["percent_off", "fixed_off", "buy_x_get_y"]
    value: Decimal = Field(..., gt=0)
    valid_from: date
    valid_to: date
    max_total_uses: int = Field(..., gt=0)
    per_customer_limit: int = Field(default=1, gt=0)
    stackable: bool = False
    campaign_id: str = Field(..., min_length=1)

    @model_validator(mode="after")
    def _validate_coupon_rules(self) -> "Coupon":
        if self.valid_to < self.valid_from:
            raise ValueError("valid_to must be on or after valid_from")
        if self.type == "percent_off" and not (Decimal("1") <= self.value <= Decimal("50")):
            raise ValueError("percent_off value must be between 1 and 50")
        return self


class CouponRedemption(BaseModel):
    """Table 'coupon_redemption': Coupon usage. Constraint: UNIQUE(code, txn_id)."""

    unique_constraints: ClassVar[tuple[tuple[str, ...], ...]] = (("code", "txn_id"),)

    id: UUID = Field(default_factory=uuid4)
    code: str = Field(..., min_length=1)
    member_id: UUID
    txn_id: UUID
    value_applied: Decimal = Field(..., ge=0)
    redeemed_at: datetime = Field(default_factory=_utc_now)


class Campaign(BaseModel):
    """Table 'campaign': Budget tracking."""

    campaign_id: str = Field(..., min_length=1)
    budget_inr: Decimal = Field(..., gt=0)
    alert_threshold_pct: int = Field(default=ALERT_THRESHOLD_PCT, ge=1, le=100)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def _validate_campaign_dates(self) -> "Campaign":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self
