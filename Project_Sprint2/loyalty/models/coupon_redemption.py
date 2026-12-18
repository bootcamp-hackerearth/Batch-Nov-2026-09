from loyalty.extensions import db
from sqlalchemy import ForeignKey, UniqueConstraint


class CouponRedemption(db.Model):
    __tablename__ = "coupon_redemption"

    id = db.Column(
        db.CHAR(36),
        primary_key=True
    )

    code = db.Column(
        db.String(50),
        ForeignKey("coupon.code"),
        nullable=False
    )

    member_id = db.Column(
        db.CHAR(36),
        ForeignKey("member.member_id"),
        nullable=False
    )

    txn_id = db.Column(
        db.CHAR(36),
        nullable=False
    )

    value_applied = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    redeemed_at = db.Column(
        db.TIMESTAMP,
        nullable=False,
        server_default=db.func.current_timestamp()
    )

    coupon = db.relationship("Coupon", backref="redemptions")

    __table_args__ = (
        UniqueConstraint(
            "code",
            "txn_id",
            name="uq_coupon_txn"
        ),
    )