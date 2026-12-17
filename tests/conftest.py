import pytest
from sqlalchemy import text

from reporting import create_app
from reporting.extensions import db


@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False
    })

    with app.app_context():
        with db.engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE member (
                    member_id VARCHAR(20) PRIMARY KEY,
                    mobile_hash VARCHAR(255),
                    email_hash VARCHAR(255),
                    tier VARCHAR(50),
                    created_at DATETIME
                )
            """))
            connection.execute(text("""
                CREATE TABLE points_ledger (
                    entry_id VARCHAR(20) PRIMARY KEY,
                    member_id VARCHAR(20),
                    entry_type VARCHAR(50),
                    points INTEGER,
                    source_ref VARCHAR(255),
                    campaign_id VARCHAR(20),
                    created_at DATETIME,
                    expires_at DATETIME
                )
            """))

            connection.execute(text("""
                INSERT INTO member (member_id, mobile_hash, email_hash, tier, created_at)
                VALUES
                    ('M001', 'mh001', 'eh001', 'Silver', '2026-01-01'),
                    ('M002', 'mh002', 'eh002', 'Gold', '2026-01-02'),
                    ('M003', 'mh003', 'eh003', 'Platinum', '2026-01-03')
            """))
            connection.execute(text("""
                INSERT INTO points_ledger
                    (entry_id, member_id, entry_type, points, source_ref, campaign_id, created_at, expires_at)
                VALUES
                    ('E001', 'M001', 'earn', 500, NULL, NULL, '2026-02-01', NULL),
                    ('E002', 'M001', 'earn', 200, NULL, NULL, '2026-02-02', NULL),
                    ('E003', 'M001', 'redeem', -200, NULL, NULL, '2026-02-03', NULL),
                    ('E004', 'M002', 'earn', 600, NULL, NULL, '2026-02-04', NULL),
                    ('E005', 'M002', 'expire', -100, NULL, NULL, '2026-02-05', NULL)
            """))

    yield app


@pytest.fixture()
def client(app):
    return app.test_client()
