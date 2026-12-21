from sqlalchemy import text

from reporting.extensions import db


def test_tier_report_api_success(client):
    response = client.get("/api/v1/reports/tiers")

    assert response.status_code == 200
    assert response.is_json

    result = response.get_json()
    assert set(result.keys()) == {"report", "count", "summary", "data"}
    assert result["report"] == "membership_tiers"
    assert result["count"] == 3
    assert [row["tier"] for row in result["data"]] == ["Silver", "Gold", "Platinum"]


def test_tier_member_counts_and_percentages(client):
    response = client.get("/api/v1/reports/tiers")
    result = response.get_json()

    assert result["summary"] == {
        "total_members": 3,
        "tiers_present": 3,
        "distribution": {"Silver": 1, "Gold": 1, "Platinum": 1},
    }

    for tier_name in ("Silver", "Gold", "Platinum"):
        row = next(item for item in result["data"] if item["tier"] == tier_name)
        assert row["member_count"] == 1
        assert row["distribution_pct"] == 33.33


def test_tier_earned_and_redeemed_points_aggregation(app, client):
    # Insert a reverse entry to confirm earn and redeem aggregations exclude reversals
    with app.app_context():
        db.session.execute(text("""
            INSERT INTO points_ledger
                (entry_id, member_id, entry_type, points, source_ref, campaign_id, created_at, expires_at)
            VALUES
                ('E006', 'M001', 'reverse', 150, 'REV-1', NULL, '2026-02-06', NULL)
        """))
        db.session.commit()

    response = client.get("/api/v1/reports/tiers")
    data = response.get_json()["data"]

    silver = next(row for row in data if row["tier"] == "Silver")
    assert silver["total_earned_points"] == 700
    assert silver["total_redeemed_points"] == 200
    assert silver["avg_earned_points"] == 700.0
    assert silver["members_above_avg_earners"] == 1

    gold = next(row for row in data if row["tier"] == "Gold")
    assert gold["total_earned_points"] == 600
    assert gold["total_redeemed_points"] == 0
    assert gold["avg_earned_points"] == 600.0
    assert gold["members_above_avg_earners"] == 1


def test_members_without_transactions_and_empty_tier(app, client):
    # M003 (Platinum) has zero ledger rows; also test Gold having 0 members
    with app.app_context():
        db.session.execute(text("DELETE FROM points_ledger WHERE member_id = 'M002'"))
        db.session.execute(text("DELETE FROM member WHERE member_id = 'M002'"))
        db.session.commit()

    response = client.get("/api/v1/reports/tiers")
    result = response.get_json()

    assert result["count"] == 3
    assert result["summary"]["distribution"] == {"Silver": 1, "Gold": 0, "Platinum": 1}

    gold = next(row for row in result["data"] if row["tier"] == "Gold")
    assert gold["member_count"] == 0
    assert gold["distribution_pct"] == 0.0
    assert gold["total_earned_points"] == 0
    assert gold["total_redeemed_points"] == 0

    platinum = next(row for row in result["data"] if row["tier"] == "Platinum")
    assert platinum["member_count"] == 1
    assert platinum["distribution_pct"] == 50.0
    assert platinum["total_earned_points"] == 0
    assert platinum["total_redeemed_points"] == 0


def test_prevents_duplicate_member_counting_with_multiple_transactions(app, client):
    # M001 already has 3 ledger rows (E001, E002, E003); add 2 more rows for M001
    with app.app_context():
        db.session.execute(text("""
            INSERT INTO points_ledger
                (entry_id, member_id, entry_type, points, source_ref, campaign_id, created_at, expires_at)
            VALUES
                ('E007', 'M001', 'earn', 300, 'TXN-7', NULL, '2026-02-07', NULL),
                ('E008', 'M001', 'redeem', -50, 'RED-8', NULL, '2026-02-08', NULL)
        """))
        db.session.commit()

    response = client.get("/api/v1/reports/tiers")
    result = response.get_json()
    silver = next(row for row in result["data"] if row["tier"] == "Silver")

    assert silver["member_count"] == 1
    assert result["summary"]["total_members"] == 3
    assert silver["total_earned_points"] == 1000
    assert silver["total_redeemed_points"] == 250
    assert silver["avg_transactions_per_member"] == 5.0


def test_empty_database_returns_valid_zeroed_structure(app, client):
    with app.app_context():
        db.session.execute(text("DELETE FROM points_ledger"))
        db.session.execute(text("DELETE FROM member"))
        db.session.commit()

    response = client.get("/api/v1/reports/tiers")
    assert response.status_code == 200

    result = response.get_json()
    assert result["report"] == "membership_tiers"
    assert result["count"] == 3
    assert result["summary"] == {
        "total_members": 0,
        "tiers_present": 0,
        "distribution": {"Silver": 0, "Gold": 0, "Platinum": 0},
    }
    for row in result["data"]:
        assert row["member_count"] == 0
        assert row["distribution_pct"] == 0.0
        assert row["avg_earned_points"] == 0.0
        assert row["total_earned_points"] == 0
        assert row["total_redeemed_points"] == 0
        assert row["members_above_avg_earners"] == 0


def test_tier_report_is_read_only(app, client):
    with app.app_context():
        before_tiers = db.session.execute(
            text("SELECT member_id, tier FROM member ORDER BY member_id")
        ).all()

    response = client.get("/api/v1/reports/tiers")
    assert response.status_code == 200

    with app.app_context():
        after_tiers = db.session.execute(
            text("SELECT member_id, tier FROM member ORDER BY member_id")
        ).all()

    assert after_tiers == before_tiers
