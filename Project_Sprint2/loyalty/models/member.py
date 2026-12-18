import uuid

from loyalty.extensions import db
from sqlalchemy import CheckConstraint

class Member(db.Model):
    __tablename__ = "member"

    member_id = db.Column(db.CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    mobile_hash = db.Column(db.CHAR(64), nullable=False, unique=True)
    email_hash = db.Column(db.CHAR(64), nullable=True)
    tier = db.Column(db.String(10),nullable=False, default="Silver",server_default="Silver")
    created_at = db.Column(db.TIMESTAMP,nullable=False,server_default=db.func.current_timestamp())

    __table_args__ = (CheckConstraint("tier IN ('Silver', 'Gold', 'Platinum')", name="chk_member_tier"),)