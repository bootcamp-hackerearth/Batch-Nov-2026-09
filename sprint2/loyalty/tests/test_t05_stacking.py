VALIDATE = "/api/v1/coupons/validate"


def validate_with(client, code, member_id, other):
    return client.post(VALIDATE, json={
        "code": code,
        "member_id": member_id,
        "basket_total_inr": 1000,
        "items": [{"sku_id": "SKU-1", "qty": 2, "unit_price": 500}],
        "other_coupons": other,
    })


def test_t05_two_non_stackable_percent_coupons(client, make_member, make_campaign, make_coupon):
    """T-05: two non-stackable percent coupons on one basket  ->  422 'stacking not allowed'"""
    member_id, campaign_id = make_member(), make_campaign()
    coupon_a = make_coupon(campaign_id, type="percent_off", value=10)
    coupon_b = make_coupon(campaign_id, type="percent_off", value=20)

    resp = validate_with(client, coupon_a, member_id, other=[coupon_b])

    assert resp.status_code == 422
    body = resp.get_json()
    assert body["valid"] is False
    assert body["reason"] == "stacking not allowed"


def test_one_non_stackable_plus_one_stackable_is_allowed(client, make_member, make_campaign, make_coupon):
    member_id, campaign_id = make_member(), make_campaign()
    main = make_coupon(campaign_id, type="percent_off", value=10)
    extra = make_coupon(campaign_id, type="fixed_off", value=50, stackable=True)

    resp = validate_with(client, main, member_id, other=[extra])

    assert resp.status_code == 200
    assert resp.get_json()["valid"] is True


def test_any_number_of_stackable_coupons_is_allowed(client, make_member, make_campaign, make_coupon):
    member_id, campaign_id = make_member(), make_campaign()
    a = make_coupon(campaign_id, type="fixed_off", value=20, stackable=True)
    b = make_coupon(campaign_id, type="fixed_off", value=30, stackable=True)
    c = make_coupon(campaign_id, type="fixed_off", value=40, stackable=True)

    resp = validate_with(client, a, member_id, other=[b, c])

    assert resp.status_code == 200
    assert resp.get_json()["valid"] is True


def test_the_same_coupon_twice_on_one_basket_is_rejected(client, make_member, make_campaign, make_coupon):
    member_id = make_member()
    code = make_coupon(make_campaign(), type="fixed_off", value=20, stackable=True)

    resp = validate_with(client, code, member_id, other=[code])

    assert resp.status_code == 422
    assert resp.get_json()["reason"] == "stacking not allowed"


def test_unknown_coupon_in_other_coupons_is_an_invalid_body(client, make_member, make_campaign, make_coupon):
    member_id = make_member()
    code = make_coupon(make_campaign())

    resp = validate_with(client, code, member_id, other=["NOPE"])

    assert resp.status_code == 422
    assert "other_coupons" in resp.get_json()["error"]["details"]