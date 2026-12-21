"""Plain SQLAlchemy 2.0 model for the `coupon_redemption` table (TDD Section 13)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    TIMESTAMP,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import Base

if TYPE_CHECKING:
    from app.models.coupon import Coupon
    from app.models.member import Member


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CouponRedemption(Base):
    """Records coupon usage per transaction with double-use protection."""

    __tablename__ = "coupon_redemption"
    __table_args__ = (
        UniqueConstraint("code", "txn_id", name="uq_redemption_code_txn"),
        CheckConstraint("value_applied >= 0", name="chk_redemption_value_applied"),
        Index("idx_redemption_code_member", "code", "member_id"),
        Index("idx_redemption_member", "member_id"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"},
    )

    id: Mapped[str] = mapped_column(
        CHAR(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    code: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("coupon.code", name="fk_redemption_coupon", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    member_id: Mapped[str] = mapped_column(
        CHAR(36),
        ForeignKey("member.member_id", name="fk_redemption_member", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    txn_id: Mapped[str] = mapped_column(
        CHAR(36),
        nullable=False,
    )
    value_applied: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )
    redeemed_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    coupon: Mapped[Coupon] = relationship(back_populates="redemptions")
    member: Mapped[Member] = relationship(back_populates="coupon_redemptions")

    def to_dict(self) -> dict[str, str | float | None]:
        """Serialize coupon redemption for JSON API responses."""
        return {
            "id": self.id,
            "code": self.code,
            "member_id": self.member_id,
            "txn_id": self.txn_id,
            "value_applied": float(self.value_applied),
            "redeemed_at": self.redeemed_at.isoformat() if self.redeemed_at else None,
        }

    def __repr__(self) -> str:
        return (
            f"<CouponRedemption id={self.id!r} code={self.code!r} "
            f"member_id={self.member_id!r} txn_id={self.txn_id!r}>"
        )
