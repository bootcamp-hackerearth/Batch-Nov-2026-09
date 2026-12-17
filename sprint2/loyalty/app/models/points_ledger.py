import uuid
from sqlalchemy.dialects.mysql import TIMESTAMP
from app.extensions import db


class PointsLedger(db.Model):
    """Append-only points movements. Balances are derived from these rows."""
    __tablename__ = "points_ledger"

    entry_id    = db.Column(db.CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    member_id   = db.Column(db.CHAR(36), db.ForeignKey("member.member_id"), nullable=False)
    entry_type  = db.Column(db.String(10), nullable=False)
    points      = db.Column(db.Integer, nullable=False)
    source_ref  = db.Column(db.String(100), nullable=False)
    campaign_id = db.Column(db.String(50), db.ForeignKey("campaign.campaign_id"), nullable=True)
    created_at  = db.Column(TIMESTAMP(fsp=6), nullable=False,
                            server_default=db.text("CURRENT_TIMESTAMP(6)"))
    expires_at  = db.Column(db.Date, nullable=True)

    member   = db.relationship("Member",   backref=db.backref("ledger_entries", lazy="dynamic"))
    campaign = db.relationship("Campaign", backref=db.backref("ledger_entries", lazy="dynamic"))

    __table_args__ = (
        db.UniqueConstraint("member_id", "entry_type", "source_ref",
                            name="uq_ledger_member_type_ref"),
        db.CheckConstraint("entry_type IN ('earn','redeem','expire','reverse')",
                           name="ck_ledger_entry_type"),
        db.CheckConstraint(
            "(entry_type = 'earn' AND points > 0) OR "
            "(entry_type IN ('redeem','expire') AND points < 0) OR "
            "(entry_type = 'reverse' AND points <> 0)",
            name="ck_ledger_points_sign"),
        db.CheckConstraint(
            "(entry_type = 'earn' AND expires_at IS NOT NULL) OR "
            "(entry_type <> 'earn' AND expires_at IS NULL)",
            name="ck_ledger_expires_at"),
        db.Index("ix_ledger_member_created", "member_id", "created_at"),
        db.Index("ix_ledger_expires_at", "expires_at"),
    )

    def __repr__(self):
        return f"<PointsLedger {self.entry_type} {self.points} member={self.member_id}>"