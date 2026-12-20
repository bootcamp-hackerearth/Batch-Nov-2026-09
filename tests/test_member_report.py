def test_member_activity_api_success(client):
    response = client.get("/api/v1/reports/members")

    assert response.status_code == 200
    assert response.is_json


def test_member_activity_correct_transaction_counts(client):
    response = client.get("/api/v1/reports/members")
    data = response.get_json()["data"]
    counts = {row["member_id"]: row["transaction_count"] for row in data}

    assert counts == {
        "M001": 3,
        "M002": 2,
        "M003": 0
    }


def test_member_without_transactions_returns_zero(client):
    response = client.get("/api/v1/reports/members")
    data = response.get_json()["data"]
    member_m003 = next(row for row in data if row["member_id"] == "M003")

    assert member_m003["tier"] == "Platinum"
    assert member_m003["transaction_count"] == 0


def test_application_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "running",
        "module": "Loyalty Analytics and Reporting"
    }


def test_database_health_endpoint(client):
    response = client.get("/health/db")

    assert response.status_code == 200
    assert response.get_json() == {"database": "connected"}


def test_invalid_route_returns_json_error(client):
    response = client.get("/api/v1/reports/not-found")

    assert response.status_code == 404
    assert response.is_json
    assert response.get_json()["error"] == "Not Found"
