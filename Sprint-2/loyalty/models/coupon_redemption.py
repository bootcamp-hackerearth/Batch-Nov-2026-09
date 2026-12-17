
from extensions import db


# Stores coupon redemption records for members and transactions.
class CouponRedemption(db.Model):
    __tablename__ = "coupon_redemption"

    # Ensures each redemption has a unique identifier.
    id = db.Column(db.CHAR(36), primary_key=True)

    # Links the redemption to an existing coupon.
    code = db.Column(
        db.String(100),
        db.ForeignKey("coupon.code"),
        nullable=False
    )

    # Links the redemption to an existing member.
    member_id = db.Column(
        db.CHAR(36),
        db.ForeignKey("member.member_id"),
        nullable=False
    )

    # Identifies the transaction in which the coupon was used.
    txn_id = db.Column(db.CHAR(36), nullable=False)

    # Stores the discount value applied during redemption.
    value_applied = db.Column(db.Numeric(10, 2), nullable=False)

    # Records the date and time of redemption automatically.
    redeemed_at = db.Column(
        db.TIMESTAMP,
        server_default=db.func.current_timestamp()
    )

    # Prevents the same coupon from being redeemed twice
    # within the same transaction.
    __table_args__ = (
        db.UniqueConstraint(
            "code",
            "txn_id",
            name="uq_coupon_txn"
        ),
    )
