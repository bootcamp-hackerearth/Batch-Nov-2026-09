
# Imports text from SQLAlchemy.
# We use text() to provide SQL expressions as default values
# directly to the database, such as 1, 0 and 0.00.
from sqlalchemy import text

# Imports the database object created in extensions.py.
# This db object allows us to create database tables and columns.
from loyalty.extensions import db


# Coupon is a Python class representing the coupon database table.
# db.Model tells SQLAlchemy that this class is a database model.
class Coupon(db.Model):

    # Specifies the actual table name in MySQL.
    # The table will be created with the name "coupon".
    __tablename__ = "coupon"

    # UNIQUE COUPON CODE
    # Stores the coupon code entered by the customer.
    # Example: SAVE10, FLAT100, BUY2GET1.
    code = db.Column(
        db.String(50),       # Stores text up to 50 characters.
        primary_key=True     # Makes the coupon code the primary key.
                             # Therefore, every coupon code must be unique.
    )

    # COUPON DISCOUNT TYPE
    # Specifies what kind of discount the coupon provides.
    type = db.Column(
        db.String(20),       # Stores the discount type as text.
        nullable=False       # A coupon must always have a discount type.
    )

    # DISCOUNT VALUE
    # Stores how much discount the coupon provides.
    value = db.Column(
        db.Numeric(10, 2),   # Stores decimal numbers with 10 total digits
                             # and 2 digits after the decimal point.
                             # Example: 100.50 or 10.00.
        nullable=False       # Discount value cannot be empty.
    )

    # COUPON STARTING DATE
    # Specifies the date from which the coupon becomes valid.
    valid_from = db.Column(
        db.Date,             # Stores only the date, not the time.
        nullable=False       # Starting date is compulsory.
    )

    # COUPON ENDING DATE
    # Specifies the last date on which the coupon can be used.
    valid_to = db.Column(
        db.Date,             # Stores the coupon ending date.
        nullable=False       # Ending date is compulsory.
    )

    # MAXIMUM TOTAL COUPON USAGE
    # Specifies how many times the coupon can be used by all customers
    # combined.
    max_total_uses = db.Column(
        db.Integer,          # Stores a whole number.
        nullable=False       # Total usage limit is compulsory.
    )

    # MAXIMUM USAGE PER CUSTOMER
    # Specifies how many times one customer can use this coupon.
    per_customer_limit = db.Column(
        db.Integer,          # Stores the usage limit as a whole number.
        nullable=False,      # This value cannot be empty.
        default=1,           # SQLAlchemy default: use 1 if no value is supplied.
        server_default=text("1")  # Database-level default is also 1.
    )

    # COUPON STACKING
    # Determines whether customers can combine this coupon
    # with another coupon in the same order.
    stackable = db.Column(
        db.Boolean,          # Stores True or False.
        nullable=False,      # A value must always be provided.
        default=False,       # Python-side default is False.
        server_default=text("0")  # Database-side default is also False.
    )

    # ASSOCIATED CAMPAIGN
    # Identifies the promotional campaign to which the coupon belongs.
    # Example: DIWALI2026 or NEWYEAR2027.
    # campaign_id = db.Column(
    #     db.String(100),      # Stores the campaign identifier as text.
    #     nullable=False       # Every coupon must have a campaign ID.
    # )#This is before creating the campign table
        # Foreign key connecting Coupon to Campaign
    campaign_id = db.Column(
        db.String(100),
        db.ForeignKey(
            "campaign.campaign_id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    # SQLAlchemy relationship
    campaign = db.relationship(
        "Campaign",
        backref="coupons"
    )
    # MINIMUM BASKET AMOUNT
    # Specifies the minimum purchase amount required to use the coupon.
    # Example: Customer must purchase products worth at least ₹500.
    min_basket_inr = db.Column(
        db.Numeric(12, 2),   # Stores money accurately with 2 decimal places.
        nullable=False,      # Minimum basket amount cannot be empty.
        default=0,            # Python-side default is zero.
        server_default=text("0.00")  # Database-side default is ₹0.00.
    )

    # BUY QUANTITY
    # Used only for Buy-X-Get-Y coupons.
    # Example: Buy 2 products and get another product free.
    buy_qty = db.Column(
        db.Integer,          # Stores how many products the customer must buy.
        nullable=True        # Optional because other coupon types don't need it.
    )

    # GET QUANTITY
    # Stores how many free products the customer receives.
    # Example: Buy 2 and Get 1 free.
    get_qty = db.Column(
        db.Integer,          # Stores the free quantity.
        nullable=True        # Optional for percentage and fixed discounts.
    )

    # TABLE CONSTRAINTS AND INDEXES
    # __table_args__ allows us to define database rules
    # and indexes for the coupon table.
    __table_args__ = (

        # 1. COUPON TYPE CHECK CONSTRAINT
        # Only these three coupon types are allowed:
        # percent_off, fixed_off and buy_x_get_y.
        # Other values will be rejected by the database.
        db.CheckConstraint(
            "type IN "
            "('percent_off', 'fixed_off', 'buy_x_get_y')",
            name="ck_coupon_type"
        ),

        # 2. COUPON VALUE CHECK
        # Prevents negative discount values.
        # Example: -100 is rejected, but 100 is accepted.
        db.CheckConstraint(
            "value >= 0",
            name="ck_coupon_value"
        ),

        # 3. PERCENTAGE DISCOUNT CHECK
        # If the coupon type is percent_off,
        # its discount must be between 1% and 50%.
        # Example: 10% is accepted, but 70% is rejected.
        # For other coupon types, this particular rule does not apply.
        db.CheckConstraint(
            "type != 'percent_off' OR "
            "(value >= 1 AND value <= 50)",
            name="ck_coupon_percent"
        ),

        # 4. FIXED DISCOUNT CHECK
        # If the coupon type is fixed_off,
        # the discount amount must be greater than zero.
        # Example: ₹100 is accepted, but ₹0 is rejected.
        db.CheckConstraint(
            "type != 'fixed_off' OR value > 0",
            name="ck_coupon_fixed_value"
        ),

        # 5. COUPON DATE CHECK
        # The ending date must be greater than or equal to
        # the starting date.
        # A coupon cannot expire before it becomes valid.
        db.CheckConstraint(
            "valid_to >= valid_from",
            name="ck_coupon_dates"
        ),

        # 6. TOTAL USAGE LIMIT CHECK
        # The coupon must be usable at least once.
        # Zero or negative usage limits are not allowed.
        db.CheckConstraint(
            "max_total_uses > 0",
            name="ck_coupon_total_uses"
        ),

        # 7. PER-CUSTOMER USAGE CHECK
        # Every customer usage limit must be greater than zero.
        db.CheckConstraint(
            "per_customer_limit > 0",
            name="ck_coupon_customer_limit"
        ),

        # 8. USAGE LIMIT COMPARISON
        # One customer's usage limit cannot exceed
        # the total usage limit of the coupon.
        # Example:
        # Total usage = 100
        # Per customer = 5  -> Accepted.
        # Per customer = 150 -> Rejected.
        db.CheckConstraint(
            "per_customer_limit <= max_total_uses",
            name="ck_coupon_usage_limits"
        ),

        # 9. MINIMUM BASKET AMOUNT CHECK
        # The minimum purchase amount cannot be negative.
        # Example: ₹500 is accepted, but -₹100 is rejected.
        db.CheckConstraint(
            "min_basket_inr >= 0",
            name="ck_coupon_min_basket"
        ),

        # 10. BUY-X-GET-Y QUANTITY CHECK
        # If coupon type is buy_x_get_y:
        # buy_qty and get_qty must both be provided
        # and both must be greater than zero.
        #
        # For other coupon types:
        # buy_qty and get_qty must both be NULL.
        db.CheckConstraint(
            "(type = 'buy_x_get_y' "
            "AND buy_qty IS NOT NULL "
            "AND get_qty IS NOT NULL "
            "AND buy_qty > 0 AND get_qty > 0) "
            "OR "
            "(type != 'buy_x_get_y' "
            "AND buy_qty IS NULL "
            "AND get_qty IS NULL)",
            name="ck_coupon_quantities"
        ),

        # 11. COUPON VALIDITY INDEX
        # Creates an index using valid_from and valid_to.
        # Helps MySQL search coupons based on their validity dates.
        db.Index(
            "idx_coupon_validity",
            "valid_from",
            "valid_to"
        ),

        # 12. CAMPAIGN INDEX
        # Creates an index on campaign_id.
        # Helps find coupons belonging to a particular campaign.
        db.Index(
            "idx_coupon_campaign",
            "campaign_id"
        ),
    )

    # DICTIONARY CONVERSION METHOD
    # Converts the Coupon model object into a Python dictionary.
    # This is useful when sending coupon information
    # from the Flask backend to the frontend as JSON.
    def to_dict(self):

        return {

            # Returns the coupon code.
            "code": self.code,

            # Returns the coupon type.
            "type": self.type,

            # Converts the decimal discount value into a string.
            # This helps preserve its decimal representation in JSON.
            "value": str(self.value),

            # Converts the starting date into ISO format.
            # If the date is empty, returns None.
            "valid_from": (
                self.valid_from.isoformat()
                if self.valid_from else None
            ),

            # Converts the ending date into ISO format.
            "valid_to": (
                self.valid_to.isoformat()
                if self.valid_to else None
            ),

            # Returns the total usage limit.
            "max_total_uses": self.max_total_uses,

            # Returns the per-customer usage limit.
            "per_customer_limit": self.per_customer_limit,

            # Returns whether coupon stacking is allowed.
            "stackable": self.stackable,

            # Returns the campaign ID.
            "campaign_id": self.campaign_id,

            # Converts the minimum basket amount to a string.
            "min_basket_inr": str(self.min_basket_inr),

            # Returns the buy quantity.
            "buy_qty": self.buy_qty,

            # Returns the free quantity.
            "get_qty": self.get_qty
        }
