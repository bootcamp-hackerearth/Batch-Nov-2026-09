from datetime import datetime, timedelta

REDEEM = "/api/v1/loyalty/redeem"
BALANCE = "/api/v1/loyalty/members/{}/balance"


def redeem(client, member_id, points, source_ref):
    return client.post(REDEEM, json={
        "member_id": member_id,
        "points": points,
        "source_ref": source_ref,
    })


def test_t02_redeem_200_of_500(client, make_member, add_ledger):
    """T-02: balance 500, redeem 200  ->  inr_value = 50.00, balance = 300"""
    member_id = make_member()
    add_ledger(member_id, "earn", 500)

    resp = redeem(client, member_id, 200, "TXN-10")

    assert resp.status_code == 201
    body = resp.get_json()
    assert body["inr_value"] == 50.00
    assert body["balance"] == 300


def test_t02_balance_endpoint_agrees_after_redeem(client, make_member, add_ledger, ledger_of):
    member_id = make_member()
    add_ledger(member_id, "earn", 500)
    redeem(client, member_id, 200, "TXN-10")

    assert client.get(BALANCE.format(member_id)).get_json()["balance"] == 300
    (row,) = ledger_of(member_id, "redeem")
    assert row["points"] == -200                     # redemptions are stored as negative points
    assert row["source_ref"] == "TXN-10"


def test_redeem_below_minimum_is_422(client, make_member, add_ledger):
    member_id = make_member()
    add_ledger(member_id, "earn", 500)

    assert redeem(client, member_id, 150, "TXN-11").status_code == 422


def test_redeem_not_a_multiple_of_50_is_422(client, make_member, add_ledger):
    member_id = make_member()
    add_ledger(member_id, "earn", 500)

    assert redeem(client, member_id, 225, "TXN-12").status_code == 422


def test_redeem_more_than_balance_is_409(client, make_member, add_ledger, ledger_of):
    member_id = make_member()
    add_ledger(member_id, "earn", 500)

    resp = redeem(client, member_id, 600, "TXN-13")

    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "insufficient_balance"
    assert ledger_of(member_id, "redeem") == []      # a rejected request writes nothing


def test_second_redemption_on_same_transaction_is_422(client, make_member, add_ledger):
    member_id = make_member()
    add_ledger(member_id, "earn", 1000)

    assert redeem(client, member_id, 200, "TXN-14").status_code == 201
    assert redeem(client, member_id, 200, "TXN-14").status_code == 422     # R-05


def test_redeem_unknown_member_is_404(client):
    assert redeem(client, "00000000-0000-0000-0000-000000000000", 200, "TXN-15").status_code == 404


def test_redeem_uses_oldest_points_first(client, make_member, add_ledger):
    """F-02 FIFO. The old batch (300) expires in 10 days, the new batch (300) in a year.
    After redeeming 300 the old batch must be used up, so nothing is left to expire soon."""
    member_id = make_member()
    now = datetime.now()
    add_ledger(member_id, "earn", 300, created_at=now - timedelta(days=355),
               expires_at=(now + timedelta(days=10)).date())
    add_ledger(member_id, "earn", 300, created_at=now - timedelta(days=1))

    assert redeem(client, member_id, 300, "TXN-16").status_code == 201

    body = client.get(BALANCE.format(member_id)).get_json()
    assert body["balance"] == 300
    assert body["expiring_30d"] == 0                 # if newest were used first, this would be 300