
# Registers a member before testing reversal APIs.
def create_test_member(client):
    response = client.post(
        "/api/v1/members",
        json={"mobile": "9876543210"}
    )

    return response.get_json()["member_id"]


# Creates an earning transaction for testing.
def earn_test_points(client, member_id):
    return client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": member_id,
            "source_ref": "EARN-REVERSE-001",
            "net_amount_inr": 30000
        }
    )


# Tests reversal of remaining unredeemed earning points.
def test_reverse_earn_points_success(client):
    member_id = create_test_member(client)

    earn_test_points(client, member_id)

    # Redeem 200 points, leaving 100 points.
    client.post(
        "/api/v1/loyalty/redeem",
        json={
            "member_id": member_id,
            "points": 200,
            "source_ref": "REDEEM-BEFORE-REVERSE"
        }
    )

    response = client.post(
        "/api/v1/loyalty/reverse",
        json={
            "member_id": member_id,
            "source_ref": "EARN-REVERSE-001"
        }
    )

    assert response.status_code == 201
    assert response.get_json()["points_reversed"] == 100
    assert response.get_json()["balance"] == 0


# Tests that the same earning transaction cannot be reversed twice.
def test_duplicate_earn_reversal(client):
    member_id = create_test_member(client)

    earn_test_points(client, member_id)

    request_data = {
        "member_id": member_id,
        "source_ref": "EARN-REVERSE-001"
    }

    client.post("/api/v1/loyalty/reverse", json=request_data)

    response = client.post(
        "/api/v1/loyalty/reverse",
        json=request_data
    )

    assert response.status_code == 409


# Tests restoration of redeemed points.
def test_reverse_redemption_success(client):
    member_id = create_test_member(client)

    earn_test_points(client, member_id)

    # Redeem 200 points from the member's balance.
    client.post(
        "/api/v1/loyalty/redeem",
        json={
            "member_id": member_id,
            "points": 200,
            "source_ref": "REDEEM-REVERSE-001"
        }
    )

    response = client.post(
        "/api/v1/loyalty/reverse-redemption",
        json={
            "member_id": member_id,
            "source_ref": "REDEEM-REVERSE-001"
        }
    )

    assert response.status_code == 201
    assert response.get_json()["points_restored"] == 200
    assert response.get_json()["balance"] == 300


# Tests that the same redemption cannot be restored twice.
def test_duplicate_redemption_reversal(client):
    member_id = create_test_member(client)

    earn_test_points(client, member_id)

    client.post(
        "/api/v1/loyalty/redeem",
        json={
            "member_id": member_id,
            "points": 200,
            "source_ref": "REDEEM-REVERSE-002"
        }
    )

    request_data = {
        "member_id": member_id,
        "source_ref": "REDEEM-REVERSE-002"
    }

    client.post(
        "/api/v1/loyalty/reverse-redemption",
        json=request_data
    )

    response = client.post(
        "/api/v1/loyalty/reverse-redemption",
        json=request_data
    )

    assert response.status_code == 409


# Tests reversal when the original earning transaction does not exist.
def test_reverse_unknown_earning_transaction(client):
    member_id = create_test_member(client)

    response = client.post(
        "/api/v1/loyalty/reverse",
        json={
            "member_id": member_id,
            "source_ref": "UNKNOWN-EARNING"
        }
    )

    assert response.status_code == 404


# Tests restoration when the original redemption does not exist.
def test_reverse_unknown_redemption(client):
    member_id = create_test_member(client)

    response = client.post(
        "/api/v1/loyalty/reverse-redemption",
        json={
            "member_id": member_id,
            "source_ref": "UNKNOWN-REDEMPTION"
        }
    )

    assert response.status_code == 404
