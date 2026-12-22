from datetime import date, datetime, timedelta

import pytest

from app.extensions import db
from app.models import Member

TIER = "/api/v1/members/{}/tier"
RECALC = "/api/v1/tiers/recalculate"
EXPIRE = "/api/v1/points/expire"
UNKNOWN = "00000000-0000-0000-0000-000000000000"


def stored_tier(app, member_id):
    with app.app_context():
        return db.session.get(Member, member_id).tier


def in_days(n):
    return (date.today() + timedelta(days=n)).isoformat()


# ---------- tier preview ----------
def test_tier_preview_does_not_change_the_stored_tier(app, client, make_member, add_ledger):
    member_id = make_member()
    add_ledger(member_id, "earn", 5000)

    body = client.get(TIER.format(member_id)).get_json()

    assert body["stored_tier"] == "Silver"
    assert body["calculated_tier"] == "Gold"
    assert body["up_to_date"] is False
    assert body["points_earned_12m"] == 5000
    assert body["next_tier"] == {"tier": "Platinum", "points_needed": 15000}
    assert stored_tier(app, member_id) == "Silver"


def test_tier_preview_of_unknown_member_is_404(client):
    assert client.get(TIER.format(UNKNOWN)).status_code == 404


# ---------- tier recalculation ----------
@pytest.mark.parametrize("points, expected", [
    (4999, "Silver"), (5000, "Gold"), (19999, "Gold"), (20000, "Platinum")])
def test_tier_boundaries(app, client, make_member, add_ledger, points, expected):
    member_id = make_member()
    add_ledger(member_id, "earn", points)

    resp = client.post(RECALC, json={"member_id": member_id})

    assert resp.status_code == 200
    assert stored_tier(app, member_id) == expected


def test_recalculate_reports_what_changed(client, make_member, add_ledger):
    member_id = make_member()
    add_ledger(member_id, "earn", 5000)

    body = client.post(RECALC, json={"member_id": member_id}).get_json()

    assert body["tiers_changed"] == 1
    assert body["changes"] == {"Silver->Gold": 1}
    assert body["members"][0]["member_id"] == member_id


def test_redeeming_points_does_not_lower_the_tier(app, client, make_member, add_ledger):
    member_id = make_member()
    add_ledger(member_id, "earn", 5000)
    add_ledger(member_id, "redeem", -4000)               # only points EARNED count

    client.post(RECALC, json={"member_id": member_id})
    assert stored_tier(app, member_id) == "Gold"


def test_old_earnings_outside_12_months_do_not_count(app, client, make_member, add_ledger):
    member_id = make_member(tier="Gold")
    add_ledger(member_id, "earn", 5000, created_at=datetime.now() - timedelta(days=400))

    client.post(RECALC, json={"member_id": member_id})
    assert stored_tier(app, member_id) == "Silver"       # demoted


def test_recalculate_for_everyone_when_no_member_given(app, client, make_member, add_ledger):
    high, low = make_member(), make_member()
    add_ledger(high, "earn", 5000)
    add_ledger(low, "earn", 100)

    body = client.post(RECALC).get_json()                # no body at all

    assert body["tiers_changed"] == 1
    assert stored_tier(app, high) == "Gold"
    assert stored_tier(app, low) == "Silver"


def test_recalculate_unknown_member_is_404(client):
    assert client.post(RECALC, json={"member_id": UNKNOWN}).status_code == 404


def test_recalculate_invalid_as_of_is_400(client):
    resp = client.post(RECALC, json={"as_of": "tomorrow"})
    assert resp.status_code == 400
    assert "as_of" in resp.get_json()["error"]["details"]


# ---------- expiry (T-06) ----------
def test_t06_points_expire_on_day_366(client, make_member, add_ledger, ledger_of):
    """T-06: earn 100 points on day 0; run expiry on day 366 -> expire entry of -100"""
    member_id = make_member()
    add_ledger(member_id, "earn", 100)
    (earn_row,) = ledger_of(member_id, "earn")

    resp = client.post(EXPIRE, json={"as_of": in_days(366)})

    assert resp.status_code == 200
    body = resp.get_json()
    assert body["points_expired"] == 100
    assert body["members"] == {member_id: 100}
    (expire_row,) = ledger_of(member_id, "expire")
    assert expire_row["points"] == -100
    assert expire_row["source_ref"] == earn_row["entry_id"]


def test_points_are_still_valid_on_day_365(client, make_member, add_ledger, ledger_of):
    member_id = make_member()
    add_ledger(member_id, "earn", 100)

    body = client.post(EXPIRE, json={"as_of": in_days(365)}).get_json()

    assert body["entries_created"] == 0
    assert ledger_of(member_id, "expire") == []


def test_running_expiry_twice_creates_no_duplicates(client, make_member, add_ledger, ledger_of):
    member_id = make_member()
    add_ledger(member_id, "earn", 100)

    client.post(EXPIRE, json={"as_of": in_days(366)})
    second = client.post(EXPIRE, json={"as_of": in_days(366)}).get_json()

    assert second["entries_created"] == 0
    assert len(ledger_of(member_id, "expire")) == 1


def test_only_the_unredeemed_part_expires(client, make_member, add_ledger, ledger_of):
    member_id = make_member()
    add_ledger(member_id, "earn", 500)
    add_ledger(member_id, "redeem", -200)

    client.post(EXPIRE, json={"as_of": in_days(366)})

    (expire_row,) = ledger_of(member_id, "expire")
    assert expire_row["points"] == -300


def test_fully_redeemed_points_create_no_expire_entry(client, make_member, add_ledger, ledger_of):
    member_id = make_member()
    add_ledger(member_id, "earn", 200)
    add_ledger(member_id, "redeem", -200)

    client.post(EXPIRE, json={"as_of": in_days(366)})
    assert ledger_of(member_id, "expire") == []


def test_expiry_can_be_limited_to_one_member(client, make_member, add_ledger, ledger_of):
    first, second = make_member(), make_member()
    add_ledger(first, "earn", 100)
    add_ledger(second, "earn", 100)

    body = client.post(EXPIRE, json={"as_of": in_days(366), "member_id": first}).get_json()

    assert body["members"] == {first: 100}
    assert ledger_of(second, "expire") == []


def test_expire_unknown_member_is_404(client):
    assert client.post(EXPIRE, json={"member_id": UNKNOWN}).status_code == 404


# ---------- token ----------
def test_job_token_is_enforced_when_configured(app, client):
    app.config["JOB_TOKEN"] = "secret"
    try:
        assert client.post(EXPIRE, json={}).status_code == 401
        assert client.post(EXPIRE, json={}, headers={"X-Job-Token": "secret"}).status_code == 200
    finally:
        app.config["JOB_TOKEN"] = None