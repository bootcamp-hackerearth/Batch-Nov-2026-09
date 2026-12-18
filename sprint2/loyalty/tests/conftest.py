import hashlib
import uuid
from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import Campaign, Coupon, Member, PointsLedger


@pytest.fixture(scope="session")
def app():
    app = create_app("testing")
    name = app.config["SQLALCHEMY_DATABASE_URI"].rsplit("/", 1)[-1].split("?")[0]
    assert name.endswith("_test"), (
        f"Refusing to run: database '{name}' does not end with _test. Check TEST_DATABASE_URL.")
    with app.app_context():
        db.drop_all()
        db.create_all()          # tables come from the models, not from migrations
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture(autouse=True)
def clean_db(app):
    """Empty every table after each test so tests never affect each other."""
    yield
    with app.app_context():
        db.session.remove()
        for table in reversed(db.metadata.sorted_tables):    # child tables before parents
            db.session.execute(table.delete())
        db.session.commit()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_member(app):
    """Creates a member directly in the database and returns its member_id."""
    def _make(tier="Silver"):
        member_id = str(uuid.uuid4())
        with app.app_context():
            db.session.add(Member(
                member_id=member_id, tier=tier,
                mobile_hash=hashlib.sha256(member_id.encode()).hexdigest()))
            db.session.commit()
        return member_id
    return _make


@pytest.fixture
def ledger_of(app):
    """Reads a member's ledger rows straight from the database."""
    def _rows(member_id, entry_type=None):
        stmt = select(PointsLedger).where(PointsLedger.member_id == member_id)
        if entry_type:
            stmt = stmt.where(PointsLedger.entry_type == entry_type)
        with app.app_context():
            rows = db.session.execute(stmt.order_by(PointsLedger.created_at)).scalars().all()
            return [dict(entry_id=r.entry_id, entry_type=r.entry_type, points=r.points,
                         source_ref=r.source_ref, created_at=r.created_at,
                         expires_at=r.expires_at) for r in rows]
    return _rows

@pytest.fixture
def add_ledger(app):
    """Inserts a ledger row directly, e.g. 'balance 500', without using the API."""
    def _add(member_id, entry_type, points, source_ref=None, created_at=None,
             expires_at=None, campaign_id=None):
        created_at = created_at or datetime.now()        # Python time, same clock the app uses
        if entry_type == "earn" and expires_at is None:  # the schema requires it on earn rows
            expires_at = created_at.date() + timedelta(days=365)
        with app.app_context():
            db.session.add(PointsLedger(
                member_id=member_id, entry_type=entry_type, points=points,
                source_ref=source_ref or f"SEED-{uuid.uuid4().hex[:8]}",
                created_at=created_at, expires_at=expires_at, campaign_id=campaign_id))
            db.session.commit()
    return _add

@pytest.fixture
def make_campaign(app):
    """Creates a campaign running today and returns its campaign_id."""
    def _make(budget=100000, threshold=80):
        campaign_id = f"CMP-{uuid.uuid4().hex[:8]}"
        today = date.today()
        with app.app_context():
            db.session.add(Campaign(
                campaign_id=campaign_id, budget_inr=budget, alert_threshold_pct=threshold,
                start_date=today - timedelta(days=30), end_date=today + timedelta(days=30)))
            db.session.commit()
        return campaign_id
    return _make


@pytest.fixture
def make_coupon(app):
    """Creates a coupon (default: 10% off, non-stackable, valid now) and returns its code."""
    def _make(campaign_id, type="percent_off", value=10, stackable=False,
              max_total_uses=100, per_customer_limit=1):
        code = f"C{uuid.uuid4().hex[:8].upper()}"
        today = date.today()
        with app.app_context():
            db.session.add(Coupon(
                code=code, type=type, value=value, stackable=stackable,
                max_total_uses=max_total_uses, per_customer_limit=per_customer_limit,
                valid_from=today - timedelta(days=30), valid_to=today + timedelta(days=30),
                campaign_id=campaign_id))
            db.session.commit()
        return code
    return _make