from datetime import date, datetime, time, timedelta
from hashlib import sha256
from uuid import uuid4

import pytest

from sqlalchemy import select, delete

from loyalty.extensions import db

from loyalty.models.member import Member

from loyalty.models.points_ledger import PointsLedger

from loyalty.domain.balance import calculate_balance

from loyalty.jobs.expiry import run_expiry_job


# Prepare isolated test member
@pytest.fixture
def expiry_member(app):

    member_id = str(uuid4())

    with app.app_context():

        # Prevent accidental use of main database
        assert app.config["TESTING"]

        assert (
            db.engine.url.database
            == "loyalty_sprint2_test"
        )

        member = Member(

            member_id=member_id,

            mobile_hash=sha256(

                f"mobile-{member_id}".encode()

            ).hexdigest(),

            email_hash=sha256(

                f"email-{member_id}".encode()

            ).hexdigest(),

            tier="Silver"
        )

        db.session.add(member)

        db.session.commit()

    try:

        yield member_id

    finally:

        with app.app_context():

            db.session.execute(

                delete(PointsLedger)

                .where(
                    PointsLedger.member_id == member_id
                )
            )

            db.session.execute(

                delete(Member)

                .where(
                    Member.member_id == member_id
                )
            )

            db.session.commit()


# Helper to create earning entries
def create_earn_entry(
    member_id,
    points,
    earned_date
):

    entry = PointsLedger(

        entry_id=str(uuid4()),

        member_id=member_id,

        entry_type="earn",

        points=points,

        source_ref=str(uuid4()),

        campaign_id=None,

        created_at=datetime.combine(
            earned_date,
            time(10, 0)
        ),

        expires_at=earned_date + timedelta(days=365)
    )

    db.session.add(entry)

    db.session.commit()


# Helper to create historical redemption
def create_redeem_entry(
    member_id,
    points,
    redeemed_date
):

    entry = PointsLedger(

        entry_id=str(uuid4()),

        member_id=member_id,

        entry_type="redeem",

        points=-points,

        source_ref=str(uuid4()),

        campaign_id=None,

        created_at=datetime.combine(

            redeemed_date,

            time(11, 0)
        ),

        expires_at=None
    )

    db.session.add(entry)

    db.session.commit()


# TEST 1: Official T-06
def test_t06_expiry_day_366(
    app,
    expiry_member
):

    today = date.today()

    earned_date = today - timedelta(days=366)

    with app.app_context():

        create_earn_entry(

            expiry_member,

            100,

            earned_date
        )

        result = run_expiry_job(

            as_of=today,

            member_id=expiry_member
        )

        assert result["expired_points"] == 100

        assert result["expiry_entries_created"] == 1

        entries = db.session.execute(

            select(PointsLedger)

            .where(

                PointsLedger.member_id == expiry_member
            )

        ).scalars().all()

        assert calculate_balance(
            entries,
            today
        ) == 0

        expiry_entries = [

            entry

            for entry in entries

            if entry.entry_type == "expire"
        ]

        assert len(expiry_entries) == 1

        assert expiry_entries[0].points == -100


# TEST 2: Unexpired points remain available
def test_unexpired_points(
    app,
    expiry_member
):

    today = date.today()

    with app.app_context():

        create_earn_entry(

            expiry_member,

            100,

            today - timedelta(days=100)
        )

        result = run_expiry_job(

            as_of=today,

            member_id=expiry_member
        )

        assert result["expired_points"] == 0

        assert result["expiry_entries_created"] == 0


# TEST 3: Expire only unused points
def test_partial_redemption_expiry(
    app,
    expiry_member
):

    today = date.today()

    earned_date = today - timedelta(days=366)

    with app.app_context():

        create_earn_entry(

            expiry_member,

            500,

            earned_date
        )

        create_redeem_entry(

            expiry_member,

            200,

            earned_date + timedelta(days=30)
        )

        result = run_expiry_job(

            as_of=today,

            member_id=expiry_member
        )

        assert result["expired_points"] == 300

        assert result["expiry_entries_created"] == 1


# TEST 4: Prevent duplicate expiry
def test_expiry_idempotency(
    app,
    expiry_member
):

    today = date.today()

    with app.app_context():

        create_earn_entry(

            expiry_member,

            100,

            today - timedelta(days=366)
        )

        first = run_expiry_job(

            as_of=today,

            member_id=expiry_member
        )

        second = run_expiry_job(

            as_of=today,

            member_id=expiry_member
        )

        assert first["expired_points"] == 100

        assert second["expired_points"] == 0

        assert second["expiry_entries_created"] == 0


# TEST 5: Fully redeemed points cannot expire
def test_fully_redeemed_points(
    app,
    expiry_member
):

    today = date.today()

    earned_date = today - timedelta(days=366)

    with app.app_context():

        create_earn_entry(

            expiry_member,

            200,

            earned_date
        )

        create_redeem_entry(

            expiry_member,

            200,

            earned_date + timedelta(days=30)
        )

        result = run_expiry_job(

            as_of=today,

            member_id=expiry_member
        )

        assert result["expired_points"] == 0

        assert result["expiry_entries_created"] == 0


# TEST 6: Points remain valid on Day 365
def test_expiry_boundary_day_365(
    app,
    expiry_member
):

    today = date.today()

    with app.app_context():

        create_earn_entry(

            expiry_member,

            100,

            today - timedelta(days=365)
        )

        result = run_expiry_job(

            as_of=today,

            member_id=expiry_member
        )

        assert result["expired_points"] == 0

        assert result["expiry_entries_created"] == 0