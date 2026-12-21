
from extensions import db


# Stores the FIFO allocation of redeemed points.
class PointsRedemptionAllocation(db.Model):
    __tablename__ = "points_redemption_allocation"

    allocation_id = db.Column(db.CHAR(36), primary_key=True)

    # Links the allocation to the redemption ledger entry.
    redeem_entry_id = db.Column(
        db.CHAR(36),
        db.ForeignKey("points_ledger.entry_id"),
        nullable=False
    )

    # Links the allocation to the original earning entry.
    earn_entry_id = db.Column(
        db.CHAR(36),
        db.ForeignKey("points_ledger.entry_id"),
        nullable=False
    )

    # Records allocated and subsequently reversed points.
    points_allocated = db.Column(db.Integer, nullable=False)
    points_reversed = db.Column(
        db.Integer,
        nullable=False,
        server_default="0"
    )

    __table_args__ = (
        db.UniqueConstraint(
            "redeem_entry_id",
            "earn_entry_id",
            name="uq_redemption_earn"
        ),
        db.CheckConstraint(
            "points_allocated > 0",
            name="chk_points_allocated"
        ),
        db.CheckConstraint(
            "points_reversed >= 0 AND "
            "points_reversed <= points_allocated",
            name="chk_points_reversed"
        )
    )
