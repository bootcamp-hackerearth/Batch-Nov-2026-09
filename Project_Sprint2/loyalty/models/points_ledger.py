import uuid
from loyalty.extensions import db
from sqlalchemy import CheckConstraint, ForeignKey

class PointsLedger(db.Model):
    __tablename__ = "points_ledger"

    entry_id = db.Column(db.CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    member_id = db.Column(db.CHAR(36), ForeignKey("member.member_id"),nullable=False)
    entry_type = db.Column(db.String(10),nullable=False)
    points = db.Column(db.Integer,nullable=False)
    source_ref = db.Column(db.String(100),nullable=False)
    campaign_id = db.Column(db.String(50),ForeignKey("campaign.campaign_id"),nullable=True)
    created_at = db.Column(db.TIMESTAMP, nullable=False,server_default=db.func.current_timestamp())
    expires_at = db.Column(db.Date,nullable=True)

    __table_args__ = (
        CheckConstraint(
            "entry_type IN ('earn', 'redeem', 'expire', 'reverse')",
            name="chk_ledger_entry_type"
        ),

        CheckConstraint(
            "(entry_type = 'earn' AND points > 0) OR "
            "(entry_type IN ('redeem', 'expire') AND points < 0) OR "
            "(entry_type = 'reverse' AND points != 0)",
            name="chk_ledger_points_sign"
        ),

        CheckConstraint(
            "(entry_type = 'earn' AND expires_at IS NOT NULL) OR "
            "(entry_type IN ('redeem', 'expire', 'reverse') AND expires_at IS NULL)",
            name="chk_ledger_expiry"
        ),
    )