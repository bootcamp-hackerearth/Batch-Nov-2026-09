from sqlalchemy import inspect
from loyalty.extensions import db

def test_database_setup(app):
    """Verify that all expected loyalty system tables are successfully created in the database."""
    with app.app_context():
        tables = inspect(db.engine).get_table_names()
        print("Tables created:", tables)
        expected_tables = {"member", "points_ledger",
            "coupon","coupon_redemption","campaign"}
        assert expected_tables.issubset(set(tables))