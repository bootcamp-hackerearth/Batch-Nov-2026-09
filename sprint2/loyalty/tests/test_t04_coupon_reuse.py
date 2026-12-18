VALIDATE = "/api/v1/coupons/validate"
REDEEM_COUPON = "/api/v1/coupons/redeem"

TXN_1 = "aaaaaaaa-0000-0000-0000-000000000001"
TXN_2 = "aaaaaaaa-0000-0000-0000-000000000002"


def validate(client, code, member_id):
    return client.post(VALIDATE, json={
        "code": code,
        "member_id": member_id,
        "basket_total_inr": 1000,
        "items": [{"sku_id": "SKU-1", "qty": 2, "unit_price": 500}],
        "other_coupons": [],
    })


def redeem_coupon(client, code, member_id, txn_id):
    return client.post(REDEEM_COUPON, json={
        "code": code, "member_id": member_id, "txn_id": txn_id, "discount_inr": 100,
    })


def test_t04_second_validation_returns_limit_reached(client, make_member, make_campaign, make_coupon):
    """T-04: same coupon, same member, second transaction (per_customer_limit 1)
    ->  second validation returns valid false, reason 'limit reached'"""
    member_id = make_member()
    code = make_coupon(make_campaign(), per_customer_limit=1)

    first = validate(client, code, member_id)
    assert first.status_code == 200
    assert first.get_json()["valid"] is True

    assert redeem_coupon(client, code, member_id, TXN_1).status_code == 201

    second = validate(client, code, member_id)
    assert second.status_code == 200
    body = second.get_json()
    assert body["valid"] is False
    assert body["reason"] == "limit reached"
    assert body["discount_inr"] == 0.0


def test_redeeming_the_same_coupon_twice_on_one_transaction_is_409(client, make_member, make_campaign, make_coupon):
    member_id = make_member()
    code = make_coupon(make_campaign(), per_customer_limit=5)

    assert redeem_coupon(client, code, member_id, TXN_1).status_code == 201
    resp = redeem_coupon(client, code, member_id, TXN_1)

    assert resp.status_code == 409
    assert "already used" in resp.get_json()["error"]["message"]


def test_redeeming_beyond_the_per_customer_limit_is_409(client, make_member, make_campaign, make_coupon):
    member_id = make_member()
    code = make_coupon(make_campaign(), per_customer_limit=1)

    assert redeem_coupon(client, code, member_id, TXN_1).status_code == 201
    resp = redeem_coupon(client, code, member_id, TXN_2)

    assert resp.status_code == 409
    assert resp.get_json()["error"]["message"] == "limit reached"


def test_the_limit_applies_per_customer_not_to_everyone(client, make_member, make_campaign, make_coupon):
    used_by = make_member()
    someone_else = make_member()
    code = make_coupon(make_campaign(), per_customer_limit=1)
    redeem_coupon(client, code, used_by, TXN_1)

    assert validate(client, code, used_by).get_json()["reason"] == "limit reached"
    assert validate(client, code, someone_else).get_json()["valid"] is True


def test_coupon_with_no_uses_left_is_exhausted(client, make_member, make_campaign, make_coupon):
    code = make_coupon(make_campaign(), max_total_uses=1)
    redeem_coupon(client, code, make_member(), TXN_1)

    body = validate(client, code, make_member()).get_json()

    assert body["valid"] is False
    assert body["reason"] == "exhausted"