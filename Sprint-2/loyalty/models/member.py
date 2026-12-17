
from extensions import db


class Member(db.Model):
    __tablename__ = "member"

    member_id = db.Column(db.CHAR(36), primary_key=True)
    mobile_hash = db.Column(db.CHAR(64), unique=True, nullable=False)
    email_hash = db.Column(db.Text, nullable=True)
    tier = db.Column(db.String(20), server_default="Silver")
    created_at = db.Column(
        db.TIMESTAMP,
        server_default=db.func.current_timestamp()
    )
