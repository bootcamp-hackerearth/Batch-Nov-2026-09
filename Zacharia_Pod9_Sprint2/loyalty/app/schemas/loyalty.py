"""Pydantic request/response validation schemas for the loyalty blueprint."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import hashlib
from typing import Any
from uuid import UUID

from flask import Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.errors import ApiError


def parse_json_body(req: Request) -> dict[str, Any]:
    """Parse JSON request body or raise a structured 400/422 ApiError."""
    if not req.data:
        raise ApiError(
            message="Request body must be valid JSON.",
            status_code=400,
            error="bad_request",
        )
    payload = req.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError(
            message="Request body must be a JSON object.",
            status_code=400,
            error="bad_request",
        )
    return payload


def sha256_normalized(value: str) -> str:
    """Return lowercase SHA-256 hex digest of a normalized identifier."""
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()


class EarnRequest(BaseModel):
    """Request schema for POST /api/v1/loyalty/earn (TDD Section 14)."""

    model_config = ConfigDict(extra="forbid")

    member_id: UUID
    source_ref: str = Field(min_length=1, max_length=128)
    net_amount_inr: Decimal = Field(ge=Decimal("0"))
    campaign_id: str | None = Field(default=None, min_length=1, max_length=64)

    @field_validator("source_ref")
    @classmethod
    def _strip_source_ref(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("source_ref must not be blank.")
        return cleaned


class RedeemRequest(BaseModel):
    """Request schema for POST /api/v1/loyalty/redeem (TDD Section 14, F-02, R-02)."""

    model_config = ConfigDict(extra="forbid")

    member_id: UUID
    points: int = Field(strict=True)
    source_ref: str = Field(min_length=1, max_length=128)

    @field_validator("source_ref")
    @classmethod
    def _strip_source_ref(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("source_ref must not be blank.")
        return cleaned

    @field_validator("points")
    @classmethod
    def _validate_points_rule(cls, v: int) -> int:
        if v < 200 or v % 50 != 0:
            raise ValueError("Points must be at least 200 and a multiple of 50.")
        return v


class MemberCreateRequest(BaseModel):
    """Request schema for POST /api/v1/loyalty/members."""

    model_config = ConfigDict(extra="forbid")

    mobile: str | None = Field(default=None, min_length=6, max_length=32)
    mobile_hash: str | None = Field(default=None, min_length=64, max_length=64)
    email: str | None = Field(default=None, min_length=3, max_length=128)
    email_hash: str | None = Field(default=None, min_length=64, max_length=64)
    tier: str = Field(default="Silver", pattern="^(Silver|Gold|Platinum)$")

    def resolved_mobile_hash(self) -> str:
        if self.mobile_hash:
            return self.mobile_hash.lower()
        if self.mobile:
            return sha256_normalized(self.mobile)
        raise ApiError(
            message="Request validation failed.",
            status_code=422,
            error="validation_error",
            details={"mobile": ["Provide either mobile or mobile_hash."]},
        )

    def resolved_email_hash(self) -> str | None:
        if self.email_hash:
            return self.email_hash.lower()
        if self.email:
            return sha256_normalized(self.email)
        return None


class JobRunRequest(BaseModel):
    """Optional request schema for batch expiry and tier jobs."""

    model_config = ConfigDict(extra="forbid")

    as_of_date: date | None = None


class MemberUpdateRequest(BaseModel):
    """Request schema for PUT /api/v1/loyalty/members/<member_id>."""

    model_config = ConfigDict(extra="forbid")

    email: str | None = Field(default=None, min_length=3, max_length=128)
    email_hash: str | None = Field(default=None, min_length=64, max_length=64)
    tier: str | None = Field(default=None, pattern="^(Silver|Gold|Platinum)$")

    def resolved_email_hash(self) -> str | None:
        if self.email_hash:
            return self.email_hash.lower()
        if self.email:
            return sha256_normalized(self.email)
        return None


class JobRunRequest(BaseModel):
    """Optional request schema for batch expiry and tier jobs."""

    model_config = ConfigDict(extra="forbid")

    as_of_date: date | None = None
