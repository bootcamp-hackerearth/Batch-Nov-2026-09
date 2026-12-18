LIABILITY = "/api/v1/campaigns/{}/liability"
REDEEM_POINTS = "/api/v1/loyalty/redeem"
REDEEM_COUPON = "/api/v1/coupons/redeem"

from datetime import datetime, timedelta


def test_t07_alert_when_liability_reaches_80_percent(client, make_member, make_campaign, add_ledger):
    """T-07: budget 100,000; liability 80,000  ->  alert = true"""
    campaign_id = make_campaign(budget=100000)
    member_id = make_member()
    add_ledger(member_id, "earn", 320000, campaign_id=campaign_id)    # 320,000 points x 0.25 = 80,000

    resp = client.get(LIABILITY.format(campaign_id))

    assert resp.status_code == 200
    body = resp.get_json()
    assert body["liability_inr"] == 80000.0
    assert body["budget_inr"] == 100000.0
    assert body["percent_used"] == 80.0
    assert body["alert"] is True


def test_no_alert_just_below_the_threshold(client, make_member, make_campaign, add_ledger):
    campaign_id = make_campaign(budget=100000)
    add_ledger(make_member(), "earn", 319999, campaign_id=campaign_id)    # 79,999.75

    # percent_used is rounded for display (80.0), but the alert compares the exact amount
    assert client.get(LIABILITY.format(campaign_id)).get_json()["alert"] is False


def test_low_liability_is_not_an_alert(client, make_member, make_campaign, add_ledger):
    campaign_id = make_campaign(budget=100000)
    add_ledger(make_member(), "earn", 100000, campaign_id=campaign_id)    # 25,000

    body = client.get(LIABILITY.format(campaign_id)).get_json()
    assert body["liability_inr"] == 25000.0
    assert body["percent_used"] == 25.0
    assert body["alert"] is False


def test_redeemed_points_are_no_longer_liability(client, make_member, make_campaign, add_ledger):
    campaign_id = make_campaign(budget=100000)
    member_id = make_member()
    add_ledger(member_id, "earn", 1000, campaign_id=campaign_id)
    client.post(REDEEM_POINTS, json={"member_id": member_id, "points": 200, "source_ref": "TXN-1"})

    body = client.get(LIABILITY.format(campaign_id)).get_json()
    assert body["liability_inr"] == 200.0                 # 800 points left x 0.25


def test_expired_points_are_not_liability(client, make_member, make_campaign, add_ledger):
    campaign_id = make_campaign()
    add_ledger(make_member(), "earn", 1000, campaign_id=campaign_id,
               created_at=datetime.now() - timedelta(days=400),
               expires_at=(datetime.now() - timedelta(days=35)).date())

    assert client.get(LIABILITY.format(campaign_id)).get_json()["liability_inr"] == 0.0


def test_unredeemed_fixed_coupons_count_as_liability(client, make_member, make_campaign, make_coupon, add_ledger):
    campaign_id = make_campaign(budget=1000)
    member_id = make_member()
    code = make_coupon(campaign_id, type="fixed_off", value=50, max_total_uses=10)
    add_ledger(member_id, "earn", 400, campaign_id=campaign_id)           # 100 INR of points
    client.post(REDEEM_COUPON, json={
        "code": code, "member_id": member_id,
        "txn_id": "bbbbbbbb-0000-0000-0000-000000000001", "discount_inr": 50})

    body = client.get(LIABILITY.format(campaign_id)).get_json()

    assert body["liability_inr"] == 550.0                 # 100 (points) + 9 unused coupon uses x 50
    assert body["percent_used"] == 55.0
    assert body["alert"] is False


def test_unknown_campaign_is_404(client):
    assert client.get(LIABILITY.format("NOPE")).status_code == 404