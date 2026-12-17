"""Plain SQLAlchemy 2.0 model for the append-only `points_ledger` table (TDD Section 13)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
    TIMESTAMP,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import Base

if TYPE_CHECKING:
    from app.models.member import Member

VALID_ENTRY_TYPES = ("earn", "redeem", "expire", "reverse")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PointsLedger(Base):
    """Append-only points ledger recording earn, redeem, expire, and reverse movements."""

    __tablename__ = "points_ledger"
    __table_args__ = (
        UniqueConstraint(
            "member_id",
            "entry_type",
            "source_ref",
            name="uq_ledger_member_type_ref",
        ),
        CheckConstraint(
            "entry_type IN ('earn', 'redeem', 'expire', 'reverse')",
            name="chk_ledger_entry_type",
        ),
        CheckConstraint(
            "(entry_type = 'earn' AND points > 0) "
            "OR (entry_type IN ('redeem', 'expire') AND points < 0) "
            "OR (entry_type = 'reverse' AND points <> 0)",
            name="chk_ledger_points_sign",
        ),
        CheckConstraint(
            "(entry_type = 'earn' AND expires_at IS NOT NULL) "
            "OR (entry_type <> 'earn' AND expires_at IS NULL)",
            name="chk_ledger_expires_at",
        ),
        Index("idx_ledger_member_created", "member_id", "created_at"),
        Index("idx_ledger_expiry", "entry_type", "expires_at"),
        Index("idx_ledger_campaign", "campaign_id"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"},
    )

    entry_id: Mapped[str] = mapped_column(
        CHAR(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    member_id: Mapped[str] = mapped_column(
        CHAR(36),
        ForeignKey("member.member_id", name="fk_ledger_member", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    entry_type: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
    )
    points: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    source_ref: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    campaign_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    expires_at: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    member: Mapped[Member] = relationship(back_populates="ledger_entries")

    def to_dict(self) -> dict[str, str | int | None]:
        """Serialize ledger entry for JSON responses."""
        return {
            "entry_id": self.entry_id,
            "member_id": self.member_id,
            "entry_type": self.entry_type,
            "points": self.points,
            "source_ref": self.source_ref,
            "campaign_id": self.campaign_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }

    def __repr__(self) -> str:
        return (
            f"<PointsLedger entry_id={self.entry_id!r} "
            f"type={self.entry_type!r} points={self.points}>"
        )
