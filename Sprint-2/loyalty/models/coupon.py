
from extensions import db
from sqlalchemy import text


# Stores coupon definitions and their usage rules.
class Coupon(db.Model):
    __tablename__ = "coupon"

    code = db.Column(db.String(100), primary_key=True)

    # Defines the discount type and value.
    type = db.Column(db.String(30), nullable=False)
    value = db.Column(db.Numeric(10, 2), nullable=False)

    # Defines the minimum basket amount and buy quantity.
    min_basket_inr = db.Column(
        db.Numeric(10, 2),
        nullable=True
    )
    buy_quantity = db.Column(
        db.Integer,
        nullable=True
    )

    # Defines the coupon validity period.
    valid_from = db.Column(db.Date, nullable=False)
    valid_to = db.Column(db.Date, nullable=False)

    # Controls coupon usage and stacking.
    max_total_uses = db.Column(db.Integer, nullable=False)
    per_customer_limit = db.Column(
        db.Integer,
        server_default=text("1")
    )
    stackable = db.Column(
        db.Boolean,
        server_default=text("0")
    )

    # Optional reference to the associated campaign.
    campaign_id = db.Column(
        db.String(255),
        db.ForeignKey("campaign.campaign_id"),
        nullable=True
    )
