def test_t02_redeem_points_acceptance(client):
    # Register a member.
    member_response = client.post(
        "/api/v1/members",
        json={"mobile": "9100000002"}
    )

    assert member_response.status_code == 201
    member_id = member_response.get_json()["member_id"]

    # Earn 500 points.
    earn_response = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": member_id,
            "source_ref": "T02-EARN-001",
            "net_amount_inr": 50000
        }
    )

    assert earn_response.status_code == 201
    assert earn_response.get_json()["balance"] == 500

    # Redeem 200 points.
    redeem_response = client.post(
        "/api/v1/loyalty/redeem",
        json={
            "member_id": member_id,
            "points": 200,
            "source_ref": "T02-REDEEM-001"
        }
    )

    result = redeem_response.get_json()

    assert redeem_response.status_code == 201
    assert result["inr_value"] == 50.0
    assert result["balance"] == 300
