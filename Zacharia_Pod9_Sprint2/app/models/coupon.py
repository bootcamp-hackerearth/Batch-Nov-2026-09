"""Plain SQLAlchemy 2.0 model for the `coupon` definitions table (TDD Section 13)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Index, Integer, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import Base

if TYPE_CHECKING:
    from app.models.campaign import Campaign
    from app.models.coupon_redemption import CouponRedemption

VALID_COUPON_TYPES = ("percent_off", "fixed_off", "buy_x_get_y")


class Coupon(Base):
    """Coupon rule definition table linked to a promotional campaign."""

    __tablename__ = "coupon"
    __table_args__ = (
        CheckConstraint(
            "type IN ('percent_off', 'fixed_off', 'buy_x_get_y')",
            name="chk_coupon_type",
        ),
        CheckConstraint(
            "value > 0 AND (type <> 'percent_off' OR (value >= 1 AND value <= 50))",
            name="chk_coupon_value",
        ),
        CheckConstraint("valid_to >= valid_from", name="chk_coupon_dates"),
        CheckConstraint("max_total_uses > 0", name="chk_coupon_max_total_uses"),
        CheckConstraint("per_customer_limit > 0", name="chk_coupon_per_customer_limit"),
        Index("idx_coupon_campaign", "campaign_id"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"},
    )

    code: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
    )
    type: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
    )
    value: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )
    valid_from: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    valid_to: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    max_total_uses: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    per_customer_limit: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    stackable: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("0"),
    )
    campaign_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("campaign.campaign_id", name="fk_coupon_campaign", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )

    campaign: Mapped[Campaign] = relationship(back_populates="coupons")
    redemptions: Mapped[list[CouponRedemption]] = relationship(
        back_populates="coupon",
        cascade="save-update, merge",
    )

    def to_dict(self) -> dict[str, str | int | float | bool]:
        """Serialize coupon definition for JSON API responses."""
        return {
            "code": self.code,
            "type": self.type,
            "value": float(self.value),
            "valid_from": self.valid_from.isoformat(),
            "valid_to": self.valid_to.isoformat(),
            "max_total_uses": self.max_total_uses,
            "per_customer_limit": self.per_customer_limit,
            "stackable": bool(self.stackable),
            "campaign_id": self.campaign_id,
        }

    def __repr__(self) -> str:
        return f"<Coupon code={self.code!r} type={self.type!r} value={self.value}>"
