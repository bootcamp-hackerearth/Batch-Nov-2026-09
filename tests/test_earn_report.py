from sqlalchemy import text
from reporting.extensions import db# T-07: Verify successful API response
def test_earn_report_success(client):

    response = client.get("/api/v1/reports/earnings")

    assert response.status_code == 200

    data = response.get_json()

    assert data["report"] == "points_earning"
    assert data["count"] == 3


# T-08: Verify total earned points
def test_total_earned_points(client):

    response = client.get("/api/v1/reports/earnings")

    members = {
        row["member_id"]: row
        for row in response.get_json()["data"]
    }

    assert members["M001"]["total_earned"] == 700
    assert members["M002"]["total_earned"] == 600


# T-09: Verify earning transaction count
def test_earning_transaction_count(client):

    response = client.get("/api/v1/reports/earnings")

    members = {
        row["member_id"]: row
        for row in response.get_json()["data"]
    }

    assert members["M001"]["earning_transactions"] == 2
    assert members["M002"]["earning_transactions"] == 1


# T-10: Verify member with no transactions
def test_member_without_earnings(client):

    response = client.get("/api/v1/reports/earnings")

    members = {
        row["member_id"]: row
        for row in response.get_json()["data"]
    }

    assert members["M003"]["total_earned"] == 0
    assert members["M003"]["earning_transactions"] == 0


# T-11: Verify response structure
def test_earn_report_response_structure(client):

    response = client.get("/api/v1/reports/earnings")

    for row in response.get_json()["data"]:

        assert set(row.keys()) == {
            "member_id",
            "tier",
            "total_earned",
            "earning_transactions"
        }
# T-12: Verify reversal entries are excluded from gross earnings
def test_reverse_entries_are_not_counted_as_earnings(app, client):

    with app.app_context():
        with db.engine.begin() as connection:
            connection.execute(text("""
                INSERT INTO points_ledger
                    (entry_id, member_id, entry_type, points)
                VALUES
                    ('E006', 'M001', 'reverse', -100)
            """))

    response = client.get("/api/v1/reports/earnings")

    assert response.status_code == 200

    members = {
        row["member_id"]: row
        for row in response.get_json()["data"]
    }

    assert members["M001"]["total_earned"] == 700
    assert members["M001"]["earning_transactions"]==2
