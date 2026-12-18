import hashlib
from loyalty.jobs.tiers import recalculate_tiers

from datetime import date, datetime, time, timedelta
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from sqlalchemy import select, delete, text

from loyalty.extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger

from loyalty.domain.balance import (
    get_remaining_lots,
    LedgerConsistencyError
)


EARN_URL = "/api/v1/loyalty/earn"
REDEEM_URL = "/api/v1/loyalty/redeem"


# ==========================================
# COMMON TEST FIXTURES
# ==========================================

@pytest.fixture
def client(app):

    with app.app_context():

        # Protect the main application database
        assert db.engine.url.database == "loyalty_sprint2_test"

    return app.test_client()


@pytest.fixture
def member_factory(app):

    created_members = []

    def create_member():

        member_id = str(uuid4())

        mobile_hash = hashlib.sha256(
            member_id.encode()
        ).hexdigest()

        with app.app_context():

            assert db.engine.url.database == "loyalty_sprint2_test"

            member = Member(
                member_id=member_id,
                mobile_hash=mobile_hash,
                tier="Silver"
            )

            db.session.add(member)
            db.session.commit()

            created_members.append(member_id)

        return member_id

    yield create_member

    # Clean up temporary test records
    with app.app_context():

        assert db.engine.url.database == "loyalty_sprint2_test"

        for member_id in created_members:

            db.session.execute(
                delete(PointsLedger).where(
                    PointsLedger.member_id == member_id
                )
            )

            db.session.execute(
                delete(Member).where(
                    Member.member_id == member_id
                )
            )

        db.session.commit()


@pytest.fixture
def member_id(member_factory):

    return member_factory()


# ==========================================
# REUSABLE TEST FUNCTIONS
# ==========================================

def earn_request(client, member_id, amount, source_ref):

    return client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "source_ref": source_ref,
            "net_amount_inr": amount
        }
    )


def redeem_request(client, member_id, points, source_ref):

    return client.post(
        REDEEM_URL,
        json={
            "member_id": member_id,
            "points": points,
            "source_ref": source_ref
        }
    )


def balance_request(client, member_id):

    return client.get(
        f"/api/v1/loyalty/members/{member_id}/balance"
    )


def prepare_points(client, member_id, points):

    response = earn_request(
        client,
        member_id,
        points * 100,
        str(uuid4())
    )

    assert response.status_code == 201

    assert response.get_json()["points_earned"] == points


def insert_historical_earn(
    app,
    member_id,
    points,
    expiry_date
):

    entry_id = str(uuid4())

    earned_date = expiry_date - timedelta(days=365)

    with app.app_context():

        entry = PointsLedger(
            entry_id=entry_id,
            member_id=member_id,
            entry_type="earn",
            points=points,
            source_ref=str(uuid4()),
            campaign_id=None,
            created_at=datetime.combine(
                earned_date,
                time(12, 0)
            ),
            expires_at=expiry_date
        )

        db.session.add(entry)
        db.session.commit()

    return entry_id


# ==========================================
# SECTION 1: EARN POINTS
# 11 TEST CASES
# ==========================================

# Official acceptance test T-01
def test_t01_earn_points(client, app, member_id):

    response = earn_request(
        client, member_id, 1250, "T01"
    )

    assert response.status_code == 201

    assert response.get_json() == {
        "points_earned": 12,
        "balance": 12
    }

    with app.app_context():

        entry = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.source_ref == "T01"
            )
        ).scalar_one()

        assert entry.points == 12
        assert entry.entry_type == "earn"

        assert entry.expires_at == (
            date.today() + timedelta(days=365)
        )


def test_duplicate_earning(client, app, member_id):

    first = earn_request(
        client, member_id, 1250, "DUP-EARN"
    )

    second = earn_request(
        client, member_id, 1250, "DUP-EARN"
    )

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.get_json()["balance"] == 12

    with app.app_context():

        entries = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.source_ref == "DUP-EARN"
            )
        ).scalars().all()

        assert len(entries) == 1


def test_multiple_earnings(client, member_id):

    prepare_points(client, member_id, 100)
    prepare_points(client, member_id, 200)

    response = balance_request(client, member_id)

    assert response.status_code == 200
    assert response.get_json()["balance"] == 300


def test_zero_points_earning(client, member_id):

    response = earn_request(
        client, member_id, 99, "ZERO-EARN"
    )

    assert response.status_code == 201

    assert response.get_json() == {
        "points_earned": 0,
        "balance": 0
    }


def test_negative_amount(client, member_id):

    response = earn_request(
        client, member_id, -500, "NEGATIVE"
    )

    assert response.status_code == 422

    response = balance_request(client, member_id)

    assert response.get_json()["balance"] == 0


def test_unknown_earning_member(client):

    response = earn_request(
        client,
        str(uuid4()),
        1250,
        "UNKNOWN"
    )

    assert response.status_code == 404


def test_invalid_earning_json(client):

    response = client.post(EARN_URL, json=[])

    assert response.status_code == 400


def test_missing_source_ref(client, member_id):

    response = client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "net_amount_inr": 1250
        }
    )

    assert response.status_code == 400


def test_invalid_earning_member_id(client):

    response = earn_request(
        client,
        "invalid-id",
        1250,
        "INVALID-ID"
    )

    assert response.status_code == 400


def test_missing_amount(client, member_id):

    response = client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "source_ref": "MISSING-AMOUNT"
        }
    )

    assert response.status_code == 400


def test_same_reference_different_members(
    client,
    member_factory
):

    first_member = member_factory()
    second_member = member_factory()

    for current_member in (first_member, second_member):

        response = earn_request(
            client,
            current_member,
            1250,
            "SHARED-REFERENCE"
        )

        assert response.status_code == 201
        assert response.get_json()["balance"] == 12


# ==========================================
# SECTION 2: CHECK POINTS BALANCE
# 6 TEST CASES
# ==========================================

def test_balance_after_earning(client, member_id):

    prepare_points(client, member_id, 500)

    response = balance_request(client, member_id)

    assert response.status_code == 200

    assert response.get_json() == {
        "balance": 500,
        "tier": "Silver",
        "expiring_30d": 0
    }


def test_empty_member_balance(client, member_id):

    response = balance_request(client, member_id)

    assert response.status_code == 200

    assert response.get_json() == {
        "balance": 0,
        "tier": "Silver",
        "expiring_30d": 0
    }


def test_unknown_member_balance(client):

    response = balance_request(
        client,
        str(uuid4())
    )

    assert response.status_code == 404


def test_invalid_balance_member_id(client):

    response = balance_request(
        client,
        "invalid-id"
    )

    assert response.status_code == 404
    assert response.is_json


def test_expiring_points(client, app, member_id):

    insert_historical_earn(
        app,
        member_id,
        100,
        date.today() + timedelta(days=10)
    )

    response = balance_request(client, member_id)

    assert response.status_code == 200
    assert response.get_json()["balance"] == 100
    assert response.get_json()["expiring_30d"] == 100


def test_expired_points_excluded(client, app, member_id):

    insert_historical_earn(
        app,
        member_id,
        100,
        date.today() - timedelta(days=1)
    )

    response = balance_request(client, member_id)

    assert response.status_code == 200
    assert response.get_json()["balance"] == 0
    assert response.get_json()["expiring_30d"] == 0


# ==========================================
# SECTION 3: REDEEM POINTS
# ==========================================

# Official acceptance test T-02
def test_t02_redeem_points(client, app, member_id):

    prepare_points(client, member_id, 500)

    response = redeem_request(
        client, member_id, 200, "T02"
    )

    assert response.status_code == 201

    assert response.get_json() == {
        "inr_value": 50.0,
        "balance": 300
    }

    with app.app_context():

        entry = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.source_ref == "T02"
            )
        ).scalar_one()

        assert entry.entry_type == "redeem"
        assert entry.points == -200


# Seven invalid redemption scenarios
@pytest.mark.parametrize(
    "invalid_points",
    [
        0,
        150,
        225,
        200.5,
        "200",
        True,
        -200
    ]
)
def test_invalid_redemption(
    client,
    member_id,
    invalid_points
):

    prepare_points(client, member_id, 500)

    response = redeem_request(
        client,
        member_id,
        invalid_points,
        "INVALID-REDEEM"
    )

    assert response.status_code == 422

    balance = balance_request(client, member_id)

    assert balance.status_code == 200
    assert balance.get_json()["balance"] == 500


def test_insufficient_balance(client, member_id):

    prepare_points(client, member_id, 100)

    response = redeem_request(
        client,
        member_id,
        200,
        "INSUFFICIENT"
    )

    assert response.status_code == 409

    assert (
        response.get_json()["error"]["code"]
        == "INSUFFICIENT_BALANCE"
    )

    balance = balance_request(client, member_id)

    assert balance.get_json()["balance"] == 100


def test_duplicate_redemption(client, member_id):

    prepare_points(client, member_id, 500)

    first = redeem_request(
        client,
        member_id,
        200,
        "DUPLICATE-REDEEM"
    )

    second = redeem_request(
        client,
        member_id,
        200,
        "DUPLICATE-REDEEM"
    )

    assert first.status_code == 201
    assert second.status_code == 409

    assert (
        second.get_json()["error"]["code"]
        == "DUPLICATE_REDEMPTION"
    )

    balance = balance_request(client, member_id)

    assert balance.get_json()["balance"] == 300


# ==========================================
# SECTION 4: FIFO TESTING
# ==========================================

def test_fifo_redemption(client, app, member_id):

    today = date.today()

    # Older earning with 300 points
    old_entry_id = insert_historical_earn(
        app,
        member_id,
        300,
        today + timedelta(days=10)
    )

    # Newer earning with 200 points
    prepare_points(client, member_id, 200)

    response = redeem_request(
        client,
        member_id,
        350,
        "FIFO-REDEEM"
    )

    assert response.status_code == 201
    assert response.get_json()["balance"] == 150

    with app.app_context():

        entries = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id
            )
        ).scalars().all()

        lots = get_remaining_lots(entries, today)

        old_lot = next(
            lot for lot in lots
            if lot["entry_id"] == old_entry_id
        )

        # Oldest earning must be consumed first
        assert old_lot["remaining"] == 0

        new_lots = [
            lot for lot in lots
            if lot["entry_id"] != old_entry_id
        ]

        assert sum(
            lot["remaining"] for lot in new_lots
        ) == 150

    balance = balance_request(client, member_id)

    assert balance.get_json()["expiring_30d"] == 0


def test_expired_points_cannot_be_redeemed(
    client,
    app,
    member_id
):

    insert_historical_earn(
        app,
        member_id,
        500,
        date.today() - timedelta(days=1)
    )

    response = redeem_request(
        client,
        member_id,
        200,
        "EXPIRED-REDEEM"
    )

    assert response.status_code == 409

    assert (
        response.get_json()["error"]["code"]
        == "INSUFFICIENT_BALANCE"
    )


# ==========================================
# SECTION 5: ROLLBACK TEST
# ==========================================

def test_redemption_rollback(
    client,
    app,
    member_id,
    monkeypatch
):

    prepare_points(client, member_id, 500)

    original_flush = db.session.flush

    def failed_flush(*args, **kwargs):

        original_flush(*args, **kwargs)

        raise LedgerConsistencyError(
            "Simulated transaction failure"
        )

    with monkeypatch.context() as patch:

        patch.setattr(
            db.session,
            "flush",
            failed_flush
        )

        response = redeem_request(
            client,
            member_id,
            200,
            "ROLLBACK-001"
        )

        assert response.status_code == 500

    # Balance must remain unchanged
    balance = balance_request(client, member_id)

    assert balance.get_json()["balance"] == 500

    # Failed transaction must not exist
    with app.app_context():

        entry = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.source_ref == "ROLLBACK-001"
            )
        ).scalar_one_or_none()

        assert entry is None


# ==========================================
# SECTION 6: CONCURRENT REDEMPTION
# T-03 REPEATED 20 TIMES
# ==========================================

@pytest.mark.parametrize("attempt", range(1, 21))
def test_t03_concurrent_redemption(
    app,
    client,
    member_id,
    attempt
):

    # Verify actual MySQL transaction support
    with app.app_context():

        assert db.engine.dialect.name == "mysql"

        assert (
            db.engine.url.database
            == "loyalty_sprint2_test"
        )

        engines = db.session.execute(text("""
            SELECT ENGINE
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME IN ('member', 'points_ledger')
        """)).scalars().all()

        assert len(engines) == 2

        assert all(
            engine.upper() == "INNODB"
            for engine in engines
        )

    prepare_points(client, member_id, 300)

    # Synchronize both requests
    barrier = Barrier(2)

    def send_redemption(source_ref):

        # Each thread uses its own Flask client
        with app.test_client() as thread_client:

            barrier.wait(timeout=10)

            response = redeem_request(
                thread_client,
                member_id,
                200,
                source_ref
            )

            return (
                response.status_code,
                response.get_json()
            )

    # Execute concurrent requests
    with ThreadPoolExecutor(max_workers=2) as executor:

        first = executor.submit(
            send_redemption,
            f"CONCURRENT-{attempt}-A"
        )

        second = executor.submit(
            send_redemption,
            f"CONCURRENT-{attempt}-B"
        )

        results = [
            first.result(timeout=90),
            second.result(timeout=90)
        ]

    status_codes = sorted(
        result[0] for result in results
    )

    # One success and one rejection
    assert status_codes == [201, 409]

    successful_response = next(
        body for status, body in results
        if status == 201
    )

    rejected_response = next(
        body for status, body in results
        if status == 409
    )

    assert successful_response["balance"] == 100

    assert (
        rejected_response["error"]["code"]
        == "INSUFFICIENT_BALANCE"
    )

    balance = balance_request(client, member_id)

    assert balance.status_code == 200
    assert balance.get_json()["balance"] == 100

    # Exactly one redemption record must exist
    with app.app_context():

        entries = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.entry_type == "redeem"
            )
        ).scalars().all()

        assert len(entries) == 1
        assert entries[0].points == -200
        # ==========================================
# SECTION 7: MEMBERSHIP TIER TESTING
# F-03 AND R-04
# ==========================================

TIER_TEST_DATE = datetime(2026, 12, 18, 12, 0)


# Helper function to execute tier recalculation
def run_tier_job(app):

    with app.app_context():

        assert (
            db.engine.url.database
            == "loyalty_sprint2_test"
        )

        return recalculate_tiers(TIER_TEST_DATE)


# Helper function to retrieve membership tier
def tier_request(client, member_id):

    return client.get(
        f"/api/v1/loyalty/members/{member_id}/tier"
    )


# Test 1: Default Silver tier
def test_default_silver_tier(client, member_id):

    response = tier_request(
        client,
        member_id
    )

    assert response.status_code == 200

    assert response.get_json()["tier"] == "Silver"


# Tests 2 and 3: Gold and Platinum eligibility
@pytest.mark.parametrize(
    "earned_points, expected_tier",
    [
        (5000, "Gold"),
        (20000, "Platinum")
    ]
)
def test_membership_upgrade(
    client,
    app,
    member_id,
    earned_points,
    expected_tier
):

    insert_historical_earn(
        app,
        member_id,
        earned_points,
        TIER_TEST_DATE.date() + timedelta(days=300)
    )

    run_tier_job(app)

    response = tier_request(
        client,
        member_id
    )

    assert response.status_code == 200

    assert (
        response.get_json()["tier"]
        == expected_tier
    )


# Test 4: Gold to Silver downgrade
def test_membership_downgrade(
    client,
    app,
    member_id
):

    # Set existing membership tier to Gold
    with app.app_context():

        member = db.session.get(
            Member,
            member_id
        )

        member.tier = "Gold"

        db.session.commit()

    # Create earning older than 12 months
    insert_historical_earn(
        app,
        member_id,
        5000,
        TIER_TEST_DATE.date() - timedelta(days=10)
    )

    run_tier_job(app)

    response = tier_request(
        client,
        member_id
    )

    assert response.status_code == 200

    assert response.get_json()["tier"] == "Silver"


# Test 5: Platinum to Gold downgrade
def test_platinum_to_gold(
    client,
    app,
    member_id
):

    with app.app_context():

        member = db.session.get(
            Member,
            member_id
        )

        member.tier = "Platinum"

        db.session.commit()

    insert_historical_earn(
        app,
        member_id,
        5000,
        TIER_TEST_DATE.date() + timedelta(days=300)
    )

    run_tier_job(app)

    response = tier_request(
        client,
        member_id
    )

    assert response.get_json()["tier"] == "Gold"


# Test 6: Verify 12-month eligibility window
def test_tier_twelve_month_window(
    client,
    app,
    member_id
):

    # Old earning outside the eligibility window
    insert_historical_earn(
        app,
        member_id,
        20000,
        TIER_TEST_DATE.date() - timedelta(days=10)
    )

    # Exact 12-month starting boundary
    insert_historical_earn(
        app,
        member_id,
        5000,
        date(2026, 12, 18)
    )

    run_tier_job(app)

    response = tier_request(
        client,
        member_id
    )

    # Only 5000 points qualify
    assert response.get_json()["tier"] == "Gold"


# Test 7: Redemption must not reduce historical earnings
def test_redemption_does_not_reduce_tier(
    client,
    app,
    member_id
):

    insert_historical_earn(
        app,
        member_id,
        5000,
        TIER_TEST_DATE.date() + timedelta(days=300)
    )

    # Insert a historical redemption transaction
    with app.app_context():

        redemption = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="redeem",
            points=-200,
            source_ref="TIER-REDEEM",
            campaign_id=None,
            created_at=TIER_TEST_DATE - timedelta(days=1),
            expires_at=None
        )

        db.session.add(redemption)

        db.session.commit()

    run_tier_job(app)

    response = tier_request(
        client,
        member_id
    )

    assert response.get_json()["tier"] == "Gold"


# Test 8: Repeated recalculation
def test_tier_job_idempotency(
    client,
    app,
    member_id
):

    insert_historical_earn(
        app,
        member_id,
        5000,
        TIER_TEST_DATE.date() + timedelta(days=300)
    )

    run_tier_job(app)

    second_result = run_tier_job(app)

    assert second_result["tiers_updated"] == 0

    response = tier_request(
        client,
        member_id
    )

    assert response.get_json()["tier"] == "Gold"


# Test 9: Unknown member
def test_unknown_member_tier(client):

    response = tier_request(
        client,
        str(uuid4())
    )

    assert response.status_code == 404


# Test 10: Flask CLI command
def test_tier_cli_command(app, client):

    runner = app.test_cli_runner()

    result = runner.invoke(
        args=["recalculate-tiers"]
    )

    assert result.exit_code == 0

    assert (
        "Membership tier recalculation completed"
        in result.output
    )