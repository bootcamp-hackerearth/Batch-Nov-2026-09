from datetime import timedelta

EARN = "/api/v1/loyalty/earn"


def test_t01_earn_points(client, make_member):
    """T-01: net_amount_inr = 1,250  ->  points_earned = 12"""
    member_id = make_member()

    resp = client.post(EARN, json={
        "member_id": member_id,
        "source_ref": "TXN-1",
        "net_amount_inr": 1250,
    })

    assert resp.status_code == 201
    body = resp.get_json()
    assert body["points_earned"] == 12
    assert body["balance"] == 12


def test_t01_earn_row_expires_365_days_later(client, make_member, ledger_of):
    """F-01: expiry date = earn date + 365 days."""
    member_id = make_member()
    client.post(EARN, json={"member_id": member_id, "source_ref": "TXN-1", "net_amount_inr": 1250})

    (row,) = ledger_of(member_id, "earn")

    assert row["points"] == 12
    assert row["expires_at"] == row["created_at"].date() + timedelta(days=365)