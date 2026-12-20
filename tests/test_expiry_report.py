from datetime import date, timedelta

from sqlalchemy import text

from reporting.extensions import db


def test_expiry_report_api_success(client):
    response = client.get("/api/v1/reports/expiry")

    assert response.status_code == 200
    assert response.is_json

    result = response.get_json()
    assert set(result.keys()) == {"report", "count", "summary", "data"}
    assert result["report"] == "points_expiry"
    assert result["count"] == 3
    assert len(result["data"]) == 3


def test_expiry_report_identifies_expired_points_and_dates(client):
    response = client.get("/api/v1/reports/expiry")
    data = response.get_json()["data"]

    m002 = next(row for row in data if row["member_id"] == "M002")
    assert m002["tier"] == "Gold"
    assert m002["expired_points"] == 100
    assert m002["expiry_transaction_count"] == 1
    assert m002["avg_expired_points"] == 100.0
    assert m002["first_expired_date"] == "2026-02-05"
    assert m002["last_expired_date"] == "2026-02-05"


def test_members_without_expiry_return_zero_and_null_dates(client):
    response = client.get("/api/v1/reports/expiry")
    data = response.get_json()["data"]

    for member_id in ("M001", "M003"):
        row = next(item for item in data if item["member_id"] == member_id)
        assert row["expired_points"] == 0
        assert row["expiry_transaction_count"] == 0
        assert row["avg_expired_points"] == 0.0
        assert row["first_expired_date"] is None
        assert row["last_expired_date"] is None


def test_expiry_report_summary_statistics(client):
    response = client.get("/api/v1/reports/expiry")
    summary = response.get_json()["summary"]

    assert summary == {
        "total_expired_points": 100,
        "total_expiry_transactions": 1,
        "members_with_expired_points": 1,
        "avg_expired_per_transaction": 100.0,
    }


def test_earn_redeem_and_reverse_are_not_counted_as_expired(app, client):
    with app.app_context():
        db.session.execute(text("""
            INSERT INTO points_ledger
                (entry_id, member_id, entry_type, points,
                 source_ref, campaign_id, created_at, expires_at)
            VALUES
                ('E006', 'M001', 'reverse', -50,
                 'TEST-REV', NULL, '2026-02-06', NULL)
        """))
        db.session.commit()

    response = client.get("/api/v1/reports/expiry")
    data = response.get_json()["data"]
    m001 = next(row for row in data if row["member_id"] == "M001")

    assert m001["expired_points"] == 0
    assert m001["expiry_transaction_count"] == 0


def test_multiple_expiry_entries_and_scheduled_lot_dates(app, client):
    future_date = (date.today() + timedelta(days=30)).isoformat()
    with app.app_context():
        db.session.execute(
            text("""
                INSERT INTO points_ledger
                    (entry_id, member_id, entry_type, points,
                     source_ref, campaign_id, created_at, expires_at)
                VALUES
                    ('E007', 'M002', 'expire', -50,
                     'expire:E004', NULL, '2026-03-10', NULL),
                    ('E008', 'M003', 'earn', 300,
                     'TXN-FUTURE', NULL, '2026-03-11', :future_date)
            """),
            {"future_date": future_date},
        )
        db.session.commit()

    response = client.get("/api/v1/reports/expiry")
    payload = response.get_json()

    m002 = next(row for row in payload["data"] if row["member_id"] == "M002")
    assert m002["expired_points"] == 150
    assert m002["expiry_transaction_count"] == 2
    assert m002["avg_expired_points"] == 75.0
    assert m002["first_expired_date"] == "2026-02-05"
    assert m002["last_expired_date"] == "2026-03-10"

    m003 = next(row for row in payload["data"] if row["member_id"] == "M003")
    assert m003["expired_points"] == 0
    assert m003["scheduled_expiry_lot_count"] == 1
    assert m003["next_scheduled_expiry_date"] == future_date

    assert payload["summary"] == {
        "total_expired_points": 150,
        "total_expiry_transactions": 2,
        "members_with_expired_points": 1,
        "avg_expired_per_transaction": 75.0,
    }


def test_expiry_report_is_read_only(app, client):
    with app.app_context():
        before_count = db.session.execute(
            text("SELECT COUNT(*) FROM points_ledger")
        ).scalar_one()

    response = client.get("/api/v1/reports/expiry")
    assert response.status_code == 200

    with app.app_context():
        after_count = db.session.execute(
            text("SELECT COUNT(*) FROM points_ledger")
        ).scalar_one()

    assert after_count == before_count
