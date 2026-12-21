"""Pydantic request validation schemas for the coupons blueprint."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class BasketItemSchema(BaseModel):
    """Line item inside a coupon validation basket."""

    model_config = ConfigDict(extra="forbid")

    sku_id: str = Field(min_length=1, max_length=64)
    qty: int = Field(gt=0)
    unit_price: Decimal = Field(ge=Decimal("0"))


class CouponValidateRequest(BaseModel):
    """Request schema for POST /api/v1/coupons/validate (TDD Section 14)."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=64)
    member_id: UUID
    basket_total_inr: Decimal = Field(ge=Decimal("0"))
    items: list[BasketItemSchema] = Field(default_factory=list)
    other_coupons: list[str] = Field(default_factory=list)

    @field_validator("code")
    @classmethod
    def _clean_code(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("code must not be blank.")
        return cleaned


class CouponRedeemRequest(BaseModel):
    """Request schema for POST /api/v1/coupons/redeem (TDD Section 14)."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=64)
    member_id: UUID
    txn_id: UUID
    discount_inr: Decimal = Field(ge=Decimal("0"))

    @field_validator("code")
    @classmethod
    def _clean_code(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("code must not be blank.")
        return cleaned


class CouponCreateRequest(BaseModel):
    """Request schema for POST /api/v1/coupons."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=64)
    type: str = Field(pattern="^(percent_off|fixed_off|buy_x_get_y)$")
    value: Decimal = Field(gt=Decimal("0"))
    valid_from: date
    valid_to: date
    max_total_uses: int = Field(gt=0)
    per_customer_limit: int = Field(default=1, gt=0)
    stackable: bool = False
    campaign_id: str = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def _check_rules(self) -> CouponCreateRequest:
        if self.valid_to < self.valid_from:
            raise ValueError("valid_to must be on or after valid_from.")
        if self.type == "percent_off" and (self.value < Decimal("1") or self.value > Decimal("50")):
            raise ValueError("percent_off value must be between 1 and 50.")
        return self


class CouponUpdateRequest(BaseModel):
    """Request schema for PUT /api/v1/coupons/<code>."""

    model_config = ConfigDict(extra="forbid")

    value: Decimal | None = Field(default=None, gt=Decimal("0"))
    valid_from: date | None = None
    valid_to: date | None = None
    max_total_uses: int | None = Field(default=None, gt=0)
    per_customer_limit: int | None = Field(default=None, gt=0)
    stackable: bool | None = None
