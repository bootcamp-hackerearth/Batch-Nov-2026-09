def test_t01_earn_points_acceptance(client):
    # Register a member.
    member_response = client.post(
        "/api/v1/members",
        json={"mobile": "9100000001"}
    )

    assert member_response.status_code == 201
    member_id = member_response.get_json()["member_id"]

    # Earn points from a transaction of ?1,250.
    response = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": member_id,
            "source_ref": "T01-ACCEPTANCE-001",
            "net_amount_inr": 1250
        }
    )

    result = response.get_json()

    assert response.status_code == 201
    assert result["points_earned"] == 12
    assert result["balance"] == 12
