
from extensions import db


# Stores campaign budget and date information.
class Campaign(db.Model):
    __tablename__ = "campaign"

    # Unique identifier and budget allocated to the campaign.
    campaign_id = db.Column(db.String(255), primary_key=True)
    budget_inr = db.Column(db.Numeric(14, 2), nullable=False)

    # Percentage of budget at which the alert is triggered.
    alert_threshold_pct = db.Column(
        db.Integer,
        server_default="80"
    )

    # Defines the campaign's active period.
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
