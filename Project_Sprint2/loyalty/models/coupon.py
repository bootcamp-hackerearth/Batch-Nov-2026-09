from loyalty.extensions import db
from sqlalchemy import CheckConstraint, ForeignKey

class Coupon(db.Model):
    __tablename__ = "coupon"

    code = db.Column(db.String(50), primary_key=True)
    type = db.Column(db.String(20), nullable=False)
    value = db.Column(db.Numeric(10, 2), nullable=False)
    valid_from = db.Column(db.Date, nullable=False)
    valid_to = db.Column(db.Date,nullable=False)
    max_total_uses = db.Column(db.Integer,nullable=False)
    per_customer_limit = db.Column(db.Integer,nullable=False,default=1, server_default="1")
    stackable = db.Column(db.Boolean, nullable=False,default=False,server_default=db.false())
    campaign_id = db.Column(db.String(50),ForeignKey("campaign.campaign_id"), nullable=True)
    campaign = db.relationship("Campaign", backref="coupons")

    __table_args__ = (
        CheckConstraint(
            "type IN ('percent_off', 'fixed_off', 'buy_x_get_y')",
            name="chk_coupon_type"
        ),

        CheckConstraint(
            "type != 'percent_off' OR (value >= 1 AND value <= 50)",
            name="chk_coupon_percent"
        ),

        CheckConstraint(
            "valid_from <= valid_to",
            name="chk_coupon_dates"
        ),

        CheckConstraint(
            "max_total_uses > 0 AND per_customer_limit > 0",
            name="chk_coupon_limits"
        ),
    )