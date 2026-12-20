
# Import text from SQLAlchemy.
# text() allows us to provide SQL expressions as default values
# directly to the database.
from sqlalchemy import text

# Import the database object created in extensions.py.
# We use this object to define database tables and columns.
from loyalty.extensions import db


# Campaign is a Python class representing the Campaign database table.
# db.Model tells SQLAlchemy that this class is a database model.
class Campaign(db.Model):

    # Specifies the actual MySQL table name.
    # The table will be created with the name "campaign".
    __tablename__ = "campaign"

    # UNIQUE CAMPAIGN IDENTIFIER
    # Stores the unique identification code of each campaign.
    # Example: DIWALI2026, NEWYEAR2027, PONGAL2027.
    campaign_id = db.Column(
        db.String(100),      # Stores text up to 100 characters.
        primary_key=True     # Makes campaign_id the primary key.
                             # Every campaign must have a unique ID.
    )

    # TOTAL CAMPAIGN BUDGET
    # Stores the total amount of money allocated to the campaign.
    # Example: ₹1,00,000.
    budget_inr = db.Column(
        db.Numeric(14, 2),   # Stores decimal values accurately.
                             # 14 = Total number of digits.
                             # 2 = Number of digits after decimal point.
        nullable=False       # Campaign budget is compulsory.
    )

    # ALERT THRESHOLD PERCENTAGE
    # Specifies the percentage of the campaign budget
    # at which the application should generate an alert.
    #
    # Example:
    # Budget = ₹1,00,000
    # Alert threshold = 80%
    # Alert is generated when spending reaches ₹80,000.
    alert_threshold_pct = db.Column(
        db.Integer,          # Stores a whole number.
        nullable=False,      # Alert threshold cannot be empty.
        default=80,           # Python-side default value is 80.
        server_default=text("80")  # Database-side default value is 80.
    )

    # CAMPAIGN STARTING DATE
    # Specifies the date from which the campaign becomes active.
    # Example: 01-12-2026.
    start_date = db.Column(
        db.Date,             # Stores date only, not time.
        nullable=False       # Starting date is compulsory.
    )

    # CAMPAIGN ENDING DATE
    # Specifies the last date of the campaign.
    # Example: 31-12-2026.
    end_date = db.Column(
        db.Date,             # Stores the ending date.
        nullable=False       # Ending date is compulsory.
    )

    # DATABASE CONSTRAINTS AND INDEXES
    # __table_args__ allows us to define additional
    # database validation rules and indexes.
    __table_args__ = (

        # 1. CAMPAIGN BUDGET CHECK
        # Campaign budget must be greater than zero.
        #
        # Example:
        # ₹1,00,000 -> Accepted.
        # ₹500 -> Accepted.
        # ₹0 -> Rejected.
        # -₹1,000 -> Rejected.
        db.CheckConstraint(
            "budget_inr > 0",
            name="ck_campaign_budget"
        ),

        # 2. ALERT THRESHOLD CHECK
        # Alert percentage must be between 1 and 100.
        #
        # Example:
        # 80 -> Accepted.
        # 50 -> Accepted.
        # 100 -> Accepted.
        # 0 -> Rejected.
        # 150 -> Rejected.
        db.CheckConstraint(
            "alert_threshold_pct BETWEEN 1 AND 100",
            name="ck_campaign_threshold"
        ),

        # 3. CAMPAIGN DATE CHECK
        # The ending date must be greater than or equal to
        # the starting date.
        #
        # Example:
        # Start: 01-12-2026
        # End:   31-12-2026 -> Accepted.
        #
        # Start: 31-12-2026
        # End:   01-12-2026 -> Rejected.
        db.CheckConstraint(
            "end_date >= start_date",
            name="ck_campaign_dates"
        ),

        # 4. CAMPAIGN DATE INDEX
        # Creates an index using start_date and end_date.
        #
        # Helps MySQL search campaigns based on their dates
        # more efficiently.
        db.Index(
            "idx_campaign_dates",
            "start_date",
            "end_date"
        ),
    )

    # DICTIONARY CONVERSION METHOD
    # Converts the Campaign model object into a Python dictionary.
    # This is useful when sending campaign information
    # from Flask backend to frontend through JSON.

    def to_dict(self):

        return {

            # Returns the campaign's unique ID.
            "campaign_id": self.campaign_id,

            # Converts the budget into a string.
            # This preserves its decimal representation.
            "budget_inr": str(self.budget_inr),

            # Returns the alert threshold percentage.
            "alert_threshold_pct": self.alert_threshold_pct,

            # Converts the starting date into ISO format.
            # If the date is empty, returns None.
            "start_date": (
                self.start_date.isoformat()
                if self.start_date else None
            ),

            # Converts the ending date into ISO format.
            # If the date is empty, returns None.
            "end_date": (
                self.end_date.isoformat()
                if self.end_date else None
            )
        }
