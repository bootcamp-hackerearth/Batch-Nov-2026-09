import uuid
from sqlalchemy.dialects.mysql import TIMESTAMP
from app.extensions import db


class CouponRedemption(db.Model):
    """One row per coupon applied to a transaction."""
    __tablename__ = "coupon_redemption"

    id            = db.Column(db.CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code          = db.Column(db.String(50), db.ForeignKey("coupon.code"), nullable=False)
    member_id     = db.Column(db.CHAR(36), db.ForeignKey("member.member_id"), nullable=False)
    txn_id        = db.Column(db.CHAR(36), nullable=False)
    value_applied = db.Column(db.Numeric(10, 2), nullable=False)
    redeemed_at   = db.Column(TIMESTAMP(fsp=6), nullable=False,
                              server_default=db.text("CURRENT_TIMESTAMP(6)"))

    coupon = db.relationship("Coupon", backref=db.backref("redemptions", lazy="dynamic"))
    member = db.relationship("Member", backref=db.backref("coupon_redemptions", lazy="dynamic"))

    __table_args__ = (
        db.UniqueConstraint("code", "txn_id", name="uq_redemption_code_txn"),
        db.CheckConstraint("value_applied >= 0", name="ck_redemption_value"),
        db.Index("ix_redemption_code_member", "code", "member_id"),
        db.Index("ix_redemption_txn", "txn_id"),
    )

    def __repr__(self):
        return f"<CouponRedemption {self.code} txn={self.txn_id}>"