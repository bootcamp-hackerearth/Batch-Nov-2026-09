


# Registers a member before testing the Earn API.
def create_test_member(client):
    response = client.post(
        "/api/v1/members",
        json={"mobile": "9876543210"}
    )

    return response.get_json()["member_id"]


# Tests successful points earning.
def test_earn_points_success(client):
    member_id = create_test_member(client)

    response = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": member_id,
            "source_ref": "EARN-TEST-001",
            "net_amount_inr": 1250
        }
    )

    assert response.status_code == 201
    assert response.get_json()["points_earned"] == 12
    assert response.get_json()["balance"] == 12


# Tests that the same transaction cannot earn points twice.
def test_duplicate_earn_transaction(client):
    member_id = create_test_member(client)

    request_data = {
        "member_id": member_id,
        "source_ref": "EARN-TEST-002",
        "net_amount_inr": 1000
    }

    client.post("/api/v1/loyalty/earn", json=request_data)

    response = client.post(
        "/api/v1/loyalty/earn",
        json=request_data
    )

    assert response.status_code == 200
    assert response.get_json()["points_earned"] == 10
    assert response.get_json()["balance"] == 10


# Tests earning points for a member who does not exist.
def test_earn_points_member_not_found(client):
    response = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": "00000000-0000-0000-0000-000000000000",
            "source_ref": "EARN-TEST-003",
            "net_amount_inr": 1000
        }
    )

    assert response.status_code == 404


# Tests that a negative transaction amount is rejected.
def test_earn_points_negative_amount(client):
    member_id = create_test_member(client)

    response = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": member_id,
            "source_ref": "EARN-TEST-004",
            "net_amount_inr": -100
        }
    )

    assert response.status_code == 422


# Tests that amounts below ₹100 earn zero points.
def test_earn_points_below_hundred(client):
    member_id = create_test_member(client)

    response = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": member_id,
            "source_ref": "EARN-TEST-005",
            "net_amount_inr": 99
        }
    )

    assert response.status_code == 201
    assert response.get_json()["points_earned"] == 0
    assert response.get_json()["balance"] == 0
