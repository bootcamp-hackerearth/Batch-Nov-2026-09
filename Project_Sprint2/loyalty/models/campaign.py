from loyalty.extensions import db
from sqlalchemy import CheckConstraint

class Campaign(db.Model):
    __tablename__ = "campaign"

    campaign_id = db.Column(db.String(50), primary_key=True)
    budget_inr = db.Column(db.Numeric(14, 2),nullable=False)
    alert_threshold_pct = db.Column(db.Integer,nullable=False, default=80,server_default="80")
    start_date = db.Column(db.Date,nullable=False)
    end_date = db.Column(db.Date,nullable=False)

    __table_args__ = (CheckConstraint("start_date <= end_date", name="chk_campaign_dates"),)