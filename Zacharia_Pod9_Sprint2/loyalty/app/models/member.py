"""Plain SQLAlchemy 2.0 model for the loyalty `member` table (TDD Section 13)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import CHAR, CheckConstraint, String, TIMESTAMP, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import Base

if TYPE_CHECKING:
    from app.models.coupon_redemption import CouponRedemption
    from app.models.points_ledger import PointsLedger

VALID_TIERS = ("Silver", "Gold", "Platinum")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Member(Base):
    """Loyalty member entity keyed by UUID with hashed PII identifiers."""

    __tablename__ = "member"
    __table_args__ = (
        UniqueConstraint("mobile_hash", name="uq_member_mobile_hash"),
        CheckConstraint("tier IN ('Silver', 'Gold', 'Platinum')", name="chk_member_tier"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"},
    )

    member_id: Mapped[str] = mapped_column(
        CHAR(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    mobile_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    email_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    tier: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="Silver",
        server_default=text("'Silver'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    ledger_entries: Mapped[list[PointsLedger]] = relationship(
        back_populates="member",
        cascade="save-update, merge",
        order_by="PointsLedger.created_at",
    )
    coupon_redemptions: Mapped[list[CouponRedemption]] = relationship(
        back_populates="member",
        cascade="save-update, merge",
    )

    def to_dict(self) -> dict[str, str | None]:
        """Serialize member fields for JSON API responses."""
        return {
            "member_id": self.member_id,
            "mobile_hash": self.mobile_hash,
            "email_hash": self.email_hash,
            "tier": self.tier,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Member member_id={self.member_id!r} tier={self.tier!r}>"
