
import uuid  # Used to generate unique IDs for every redemption.

from sqlalchemy import func  # Provides database functions such as current timestamp.

from loyalty.extensions import db  # Imports SQLAlchemy database instance.


class CouponRedemption(db.Model):

    # MySQL table name.
    # This model creates a table named coupon_redemption.
    __tablename__ = "coupon_redemption"

    # Unique redemption identifier.
    # CHAR(36) stores a UUID string (example: 550e8400-e29b-41d4-a716-446655440000).
    # primary_key=True means every redemption has a unique ID.
    # uuid.uuid4() generates a new random UUID.
    id = db.Column(
        db.CHAR(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    # Foreign key referencing the Coupon table.
    # Stores which coupon was used.
    # coupon.code is the primary key in the Coupon table.
    # ondelete="RESTRICT" prevents deleting a coupon
    # while redemption records refer to it.
    code = db.Column(
        db.String(50),
        db.ForeignKey(
            "coupon.code",
            ondelete="RESTRICT"
        ),
        nullable=False  # Every redemption must have a coupon code.
    )

    # Foreign key referencing the Member table.
    # Stores which member used the coupon.
    # member.member_id is the referenced primary key.
    # ondelete="RESTRICT" prevents deleting a member
    # while redemption records refer to that member.
    member_id = db.Column(
        db.CHAR(36),
        db.ForeignKey(
            "member.member_id",
            ondelete="RESTRICT"
        ),
        nullable=False  # Every redemption must belong to a member.
    )

    # Stores the purchase transaction ID.
    # Helps identify the purchase in which the coupon was used.
    txn_id = db.Column(
        db.CHAR(36),
        nullable=False
    )

    # Stores the actual discount amount applied to the purchase.
    # Numeric(10, 2) supports decimal values such as ₹150.50.
    value_applied = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    # Stores the date and time when the coupon was redeemed.
    # server_default=func.now() tells MySQL to use the current
    # database timestamp when no value is provided.
    redeemed_at = db.Column(
        db.TIMESTAMP,
        nullable=False,
        server_default=func.now()
    )

    # SQLAlchemy relationships.
    # Allows us to access the related Coupon object using redemption.coupon.
    # backref="redemptions" allows us to access all redemptions
    # of a coupon using coupon.redemptions.
    coupon = db.relationship(
        "Coupon",
        backref="redemptions"
    )

    # Allows us to access the related Member object using redemption.member.
    # backref="coupon_redemptions" allows us to access all coupon
    # redemptions of a member using member.coupon_redemptions.
    member = db.relationship(
        "Member",
        backref="coupon_redemptions"
    )

    # Database constraints and indexes.
    __table_args__ = (

        # Prevents the same coupon from being used more than once
        # for the same transaction.
        # The combination of code and txn_id must be unique.
        db.UniqueConstraint(
            "code",
            "txn_id",
            name="uq_coupon_transaction"
        ),

        # Ensures the discount amount cannot be negative.
        db.CheckConstraint(
            "value_applied >= 0",
            name="ck_redemption_value"
        ),

        # Creates an index on coupon code and member ID.
        # Helps retrieve a member's usage of a particular coupon faster.
        db.Index(
            "idx_redemption_code_member",
            "code",
            "member_id"
        ),

        # Creates an index on transaction ID.
        # Helps find redemption records using a transaction ID.
        db.Index(
            "idx_redemption_txn",
            "txn_id"
        ),

        # Creates an index on redemption date.
        # Helps with date-based searches and reports.
        db.Index(
            "idx_redemption_date",
            "redeemed_at"
        ),
    )

    # Converts the CouponRedemption object into a Python dictionary.
    # Useful when returning redemption details through an API.
    def to_dict(self):

        return {
            "id": self.id,  # Unique redemption ID.
            "code": self.code,  # Coupon code used.
            "member_id": self.member_id,  # Member who used the coupon.
            "txn_id": self.txn_id,  # Purchase transaction ID.

            # Converts Decimal value into a string for JSON serialization.
            "value_applied": str(self.value_applied),

            # Converts timestamp into ISO format.
            # If no timestamp exists, returns None.
            "redeemed_at": (
                self.redeemed_at.isoformat()
                if self.redeemed_at else None
            )
        }
