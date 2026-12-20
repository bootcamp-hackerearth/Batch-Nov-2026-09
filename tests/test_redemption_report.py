from sqlalchemy import text
from reporting.extensions import db

def test_redemption_report_api_success(client):
    response = client.get("/api/v1/reports/redemptions")

    assert response.status_code == 200

    result = response.get_json()

    assert result["report"] == "points_redemption"
    assert result["count"] == 3
    assert len(result["data"]) == 3

def test_redemption_report_correct_points(client):
    response = client.get("/api/v1/reports/redemptions")
    data = response.get_json()["data"]

    member = next(row for row in data if row["member_id"] == "M001")

    assert member["total_redeemed_points"] == 200


def test_redemption_report_transaction_count(client):
    response = client.get("/api/v1/reports/redemptions")
    data = response.get_json()["data"]

    member = next(row for row in data if row["member_id"] == "M001")

    assert member["redemption_transaction_count"] == 1

def test_member_without_redemption_returns_zero(client):
    response = client.get("/api/v1/reports/redemptions")
    data = response.get_json()["data"]

    member = next(row for row in data if row["member_id"] == "M003")

    assert member["total_redeemed_points"] == 0
    assert member["redemption_transaction_count"] == 0
    assert member["redemption_inr_value"] == 0


def test_redemption_report_inr_conversion(client):
    response = client.get("/api/v1/reports/redemptions")
    data = response.get_json()["data"]

    member = next(row for row in data if row["member_id"] == "M001")

    assert member["redemption_inr_value"] == 50.0

def test_earn_and_expire_entries_are_not_redemptions(client):
    response = client.get("/api/v1/reports/redemptions")
    data = response.get_json()["data"]

    member = next(row for row in data if row["member_id"] == "M002")

    assert member["total_redeemed_points"] == 0
    assert member["redemption_transaction_count"] == 0
    assert member["redemption_inr_value"] == 0

def test_redemption_response_structure_and_numeric_types(client):
    response = client.get("/api/v1/reports/redemptions")
    result = response.get_json()

    assert set(result.keys()) == {"report", "count", "data"}

    member = next(
        row for row in result["data"]
        if row["member_id"] == "M001"
    )

    assert set(member.keys()) == {
        "member_id",
        "tier",
        "total_redeemed_points",
        "redemption_transaction_count",
        "redemption_inr_value",
    }

    assert isinstance(member["total_redeemed_points"], int)
    assert isinstance(member["redemption_transaction_count"], int)
    assert isinstance(member["redemption_inr_value"], (int, float))

def test_reverse_entries_are_not_counted_as_redemptions(app, client):
    with app.app_context():
        db.session.execute(text("""
            INSERT INTO points_ledger
                (entry_id, member_id, entry_type, points,
                 source_ref, campaign_id, created_at, expires_at)
            VALUES
                ('E006', 'M001', 'reverse', 200,
                 'TEST-REVERSAL', NULL, '2026-02-06', NULL)
        """))
        db.session.commit()

    response = client.get("/api/v1/reports/redemptions")
    data = response.get_json()["data"]

    member = next(row for row in data if row["member_id"] == "M001")

    assert member["total_redeemed_points"] == 200
    assert member["redemption_transaction_count"] == 1
    assert member["redemption_inr_value"] == 50.0