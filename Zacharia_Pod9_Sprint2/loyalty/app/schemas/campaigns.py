"""Pydantic request validation schemas for the campaigns blueprint."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CampaignCreateRequest(BaseModel):
    """Request schema for POST /api/v1/campaigns."""

    model_config = ConfigDict(extra="forbid")

    campaign_id: str = Field(min_length=1, max_length=64)
    budget_inr: Decimal = Field(gt=Decimal("0"))
    alert_threshold_pct: int = Field(default=80, ge=1, le=100)
    start_date: date
    end_date: date

    @field_validator("campaign_id")
    @classmethod
    def _clean_id(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("campaign_id must not be blank.")
        return cleaned

    @model_validator(mode="after")
    def _check_dates(self) -> CampaignCreateRequest:
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        return self


class CampaignUpdateRequest(BaseModel):
    """Request schema for PUT /api/v1/campaigns/<campaign_id>."""

    model_config = ConfigDict(extra="forbid")

    budget_inr: Decimal | None = Field(default=None, gt=Decimal("0"))
    alert_threshold_pct: int | None = Field(default=None, ge=1, le=100)
    start_date: date | None = None
    end_date: date | None = None
