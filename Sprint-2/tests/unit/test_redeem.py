
# Registers a member and earns 300 points.
def create_member_with_points(client, mobile):
    response = client.post(
        "/api/v1/members",
        json={"mobile": mobile}
    )

    assert response.status_code == 201
    member_id = response.get_json()["member_id"]

    earn_response = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": member_id,
            "source_ref": f"EARN-{mobile}",
            "net_amount_inr": 30000
        }
    )

    assert earn_response.status_code == 201
    assert earn_response.get_json()["points_earned"] == 300

    return member_id


# Tests successful redemption of points.
def test_redeem_points_success(client):
    member_id = create_member_with_points(client, "9000000001")

    response = client.post(
        "/api/v1/loyalty/redeem",
        json={
            "member_id": member_id,
            "points": 200,
            "source_ref": "REDEEM-TEST-001"
        }
    )

    assert response.status_code == 201
    assert response.get_json()["inr_value"] == 50.0
    assert response.get_json()["balance"] == 100


# Tests that redemption below 200 points is rejected.
def test_redeem_below_minimum(client):
    member_id = create_member_with_points(client, "9000000002")

    response = client.post(
        "/api/v1/loyalty/redeem",
        json={
            "member_id": member_id,
            "points": 150,
            "source_ref": "REDEEM-TEST-002"
        }
    )

    assert response.status_code == 422


# Tests that redemption not in multiples of 50 is rejected.
def test_redeem_invalid_multiple(client):
    member_id = create_member_with_points(client, "9000000003")

    response = client.post(
        "/api/v1/loyalty/redeem",
        json={
            "member_id": member_id,
            "points": 225,
            "source_ref": "REDEEM-TEST-003"
        }
    )

    assert response.status_code == 422


# Tests redemption when the member has insufficient points.
def test_redeem_insufficient_balance(client):
    member_id = create_member_with_points(client, "9000000004")

    response = client.post(
        "/api/v1/loyalty/redeem",
        json={
            "member_id": member_id,
            "points": 350,
            "source_ref": "REDEEM-TEST-004"
        }
    )

    assert response.status_code == 409
