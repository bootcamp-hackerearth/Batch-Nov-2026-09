import uuid
from sqlalchemy.dialects.mysql import TIMESTAMP
from app.extensions import db


class Member(db.Model):
    """Loyalty member. Only SHA-256 hashes of contact details are stored."""
    __tablename__ = "member"

    member_id   = db.Column(db.CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    mobile_hash = db.Column(db.CHAR(64), nullable=False, unique=True)   # SHA-256 of normalised mobile
    email_hash  = db.Column(db.CHAR(64), nullable=True)                  # optional
    tier        = db.Column(db.String(10), nullable=False,
                            default="Silver", server_default="Silver")
    created_at  = db.Column(TIMESTAMP(fsp=6), nullable=False,
                            server_default=db.text("CURRENT_TIMESTAMP(6)"))

    # Relationships are declared as backrefs on the other side:
    #   member.ledger_entries       (PointsLedger)
    #   member.coupon_redemptions   (CouponRedemption)

    __table_args__ = (
        db.UniqueConstraint("mobile_hash", name="uq_member_mobile_hash"),
        db.CheckConstraint("tier IN ('Silver','Gold','Platinum')", name="ck_member_tier"),
        db.CheckConstraint("CHAR_LENGTH(mobile_hash) = 64", name="ck_member_mobile_hash_len"),
        db.CheckConstraint("email_hash IS NULL OR CHAR_LENGTH(email_hash) = 64",
                           name="ck_member_email_hash_len"),
        db.Index("ix_member_tier", "tier"),
    )

    def __repr__(self):
        return f"<Member {self.member_id} tier={self.tier}>"