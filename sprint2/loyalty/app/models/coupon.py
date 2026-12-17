from app.extensions import db


class Coupon(db.Model):
    __tablename__ = "coupon"

    code               = db.Column(db.String(50), primary_key=True)
    type               = db.Column(db.String(15), nullable=False)
    value              = db.Column(db.Numeric(10, 2), nullable=False)
    valid_from         = db.Column(db.Date, nullable=False)
    valid_to           = db.Column(db.Date, nullable=False)
    max_total_uses     = db.Column(db.Integer, nullable=False)
    per_customer_limit = db.Column(db.Integer, nullable=False, default=1, server_default="1")
    stackable          = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    campaign_id        = db.Column(db.String(50), db.ForeignKey("campaign.campaign_id"), nullable=False)

    campaign = db.relationship("Campaign", backref=db.backref("coupons", lazy="select"))

    __table_args__ = (
        db.CheckConstraint("type IN ('percent_off','fixed_off','buy_x_get_y')", name="ck_coupon_type"),
        db.CheckConstraint("value > 0", name="ck_coupon_value"),
        db.CheckConstraint("type <> 'percent_off' OR value BETWEEN 1 AND 50",
                           name="ck_coupon_percent_range"),
        db.CheckConstraint("valid_to >= valid_from", name="ck_coupon_dates"),
        db.CheckConstraint("max_total_uses > 0", name="ck_coupon_max_uses"),
        db.CheckConstraint("per_customer_limit >= 1", name="ck_coupon_per_customer"),
        db.Index("ix_coupon_campaign", "campaign_id"),
    )

    def __repr__(self):
        return f"<Coupon {self.code} {self.type}={self.value}>"