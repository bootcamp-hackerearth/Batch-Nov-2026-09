
from extensions import db


# Stores points transactions for each member
class PointsLedger(db.Model):
    __tablename__ = "points_ledger"

    entry_id = db.Column(db.CHAR(36), primary_key=True)

    # Links each ledger entry to an existing member
    member_id = db.Column(
        db.CHAR(36),
        db.ForeignKey("member.member_id"),
        nullable=False
    )

    # Stores transaction details and points movement
    entry_type = db.Column(db.String(20), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    source_ref = db.Column(db.Text, nullable=False)
    campaign_id = db.Column(db.String(255), nullable=True)

    # Records transaction creation and points expiry dates
    created_at = db.Column(
        db.TIMESTAMP,
        server_default=db.func.current_timestamp()
    )

    expires_at = db.Column(db.Date, nullable=True)
