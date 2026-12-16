# 
import uuid

from sqlalchemy import func

from loyalty.extensions import db


class Member(db.Model):

    # MySQL table name
    __tablename__ = "member"

    # Unique member identifier
    member_id = db.Column(
        db.CHAR(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    # Unique SHA-256 mobile hash
    mobile_hash = db.Column(
        db.CHAR(64),
        unique=True,
        nullable=False
    )

    # Optional email hash
    email_hash = db.Column(
        db.CHAR(64),
        nullable=True
    )

    # Membership tier
    tier = db.Column(
        db.String(10),
        nullable=False,
        default="Silver",
        server_default="Silver"
    )

    # Membership creation timestamp
    created_at = db.Column(
        db.TIMESTAMP,
        nullable=False,
        server_default=func.now()
    )

    # Restrict membership to valid tiers
    __table_args__ = (
        db.CheckConstraint(
            "tier IN ('Silver', 'Gold', 'Platinum')",
            name="ck_member_tier"
        ),
    )

    # Convert Member object into a dictionary
    def to_dict(self):

        return {
            "member_id": self.member_id,
            "tier": self.tier,
            "created_at": self.created_at.isoformat()
        }