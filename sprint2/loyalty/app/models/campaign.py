from app.extensions import db


class Campaign(db.Model):
    """Budget tracking for promotions. Liability is computed from the ledger and coupons."""
    __tablename__ = "campaign"

    campaign_id         = db.Column(db.String(50), primary_key=True)
    budget_inr          = db.Column(db.Numeric(14, 2), nullable=False)
    alert_threshold_pct = db.Column(db.Integer, nullable=False, default=80, server_default="80")
    start_date          = db.Column(db.Date, nullable=False)
    end_date            = db.Column(db.Date, nullable=False)

    # Relationships are declared as backrefs on the other side:
    #   campaign.ledger_entries  (PointsLedger)
    #   campaign.coupons         (Coupon)

    __table_args__ = (
        db.CheckConstraint("budget_inr > 0", name="ck_campaign_budget"),
        db.CheckConstraint("alert_threshold_pct BETWEEN 1 AND 100", name="ck_campaign_threshold"),
        db.CheckConstraint("end_date >= start_date", name="ck_campaign_dates"),
    )

    def __repr__(self):
        return f"<Campaign {self.campaign_id} budget={self.budget_inr}>"
