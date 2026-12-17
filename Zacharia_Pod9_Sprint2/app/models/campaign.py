"""Plain SQLAlchemy 2.0 model for the `campaign` budget tracking table (TDD Section 13)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, Integer, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import Base

if TYPE_CHECKING:
    from app.models.coupon import Coupon


class Campaign(Base):
    """Promotional campaign with budget and liability alert threshold."""

    __tablename__ = "campaign"
    __table_args__ = (
        CheckConstraint("budget_inr > 0", name="chk_campaign_budget"),
        CheckConstraint(
            "alert_threshold_pct >= 1 AND alert_threshold_pct <= 100",
            name="chk_campaign_alert_pct",
        ),
        CheckConstraint("end_date >= start_date", name="chk_campaign_dates"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"},
    )

    campaign_id: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
    )
    budget_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )
    alert_threshold_pct: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=80,
        server_default=text("80"),
    )
    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    coupons: Mapped[list[Coupon]] = relationship(
        back_populates="campaign",
        cascade="save-update, merge",
    )

    def to_dict(self) -> dict[str, str | int | float]:
        """Serialize campaign fields for JSON API responses."""
        return {
            "campaign_id": self.campaign_id,
            "budget_inr": float(self.budget_inr),
            "alert_threshold_pct": self.alert_threshold_pct,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Campaign campaign_id={self.campaign_id!r} budget_inr={self.budget_inr}>"
