from datetime import date, timedelta
from loyalty.extensions import db
from loyalty.models import Member, PointsLedger

BASE_URL = "/api/v1/loyalty/members"

def create_test_member(member_id, mobile_hash):
    member = Member(
        member_id=member_id,
        mobile_hash=mobile_hash,
        email_hash=None,
        tier="Silver"
    )
    db.session.add(member)
    db.session.commit()
    return member

def add_ledger_entry(member_id, entry_type, points, source_ref,
                     expires_at=None, created_at=None):
    entry = PointsLedger(
        member_id=member_id,
        entry_type=entry_type,
        points=points,
        source_ref=source_ref,
        expires_at=expires_at
    )

    if created_at:
        entry.created_at = created_at

    db.session.add(entry)
    db.session.commit()
    return entry

#successful check balance
def test_balance_for_member_without_transactions(client, app):
    with app.app_context():
        member_id = "11111111-1111-1111-1111-111111111111"
        create_test_member(member_id, "a" * 64)

    response = client.get(f"{BASE_URL}/{member_id}/balance")

    assert response.status_code == 200
    data = response.get_json()
    assert data["balance"] == 0
    assert data["tier"] == "Silver"
    assert data["expiring_30d"] == 0

#unsuccessful check balance-member not present
def test_balance_for_unknown_member(client):
    response = client.get(f"{BASE_URL}/99999999-9999-9999-9999-999999999999/balance")
    assert response.status_code == 404
    assert response.get_json()["error"] == "Member not found"

#successful check balance-earn entries present-silver tier
def test_member_balance_with_earned_points(client, app):
    with app.app_context():
        member_id = "22222222-2222-2222-2222-222222222222"
        create_test_member(member_id, "b" * 64)

        add_ledger_entry(
            member_id, "earn", 1000, "TXN001",
            date.today() + timedelta(days=100)
        )

    response = client.get(f"{BASE_URL}/{member_id}/balance")
    assert response.status_code == 200
    assert response.get_json()["balance"] == 1000
    assert response.get_json()["tier"] == "Silver"

#successful check balance-gold tier
def test_member_gets_gold_tier(client, app):
    with app.app_context():
        member_id = "33333333-3333-3333-3333-333333333333"
        create_test_member(member_id, "c" * 64)

        add_ledger_entry(
            member_id, "earn", 5000, "TXN002",
            date.today() + timedelta(days=100)
        )

    response = client.get(f"{BASE_URL}/{member_id}/balance")
    assert response.status_code == 200
    assert response.get_json()["tier"] == "Gold"

#successful check balance-platinum tier
def test_member_gets_platinum_tier(client, app):
    with app.app_context():
        member_id = "44444444-4444-4444-4444-444444444444"
        create_test_member(member_id, "d" * 64)

        add_ledger_entry(
            member_id, "earn", 20000, "TXN003",
            date.today() + timedelta(days=100)
        )

    response = client.get(f"{BASE_URL}/{member_id}/balance")
    assert response.status_code == 200
    assert response.get_json()["tier"] == "Platinum"

#successful get- redeem entries present
def test_balance_after_redemption(client, app):
    with app.app_context():
        member_id = "66666666-6666-6666-6666-666666666666"
        create_test_member(member_id, "f" * 64)

        add_ledger_entry(
            member_id, "earn", 1000, "TXN005",
            date.today() + timedelta(days=100)
        )

        add_ledger_entry(
            member_id, "redeem", -200, "REDEEM001"
        )

    response = client.get(f"{BASE_URL}/{member_id}/balance")
    assert response.status_code == 200
    assert response.get_json()["balance"] == 800

#successful get- check expiring points
def test_points_expiring_within_30_days(client, app):
    with app.app_context():
        member_id = "77777777-7777-7777-7777-777777777777"
        create_test_member(member_id, "g" * 64)

        add_ledger_entry(
            member_id, "earn", 500, "TXN006",
            date.today() + timedelta(days=15)
        )

    response = client.get(f"{BASE_URL}/{member_id}/balance")
    assert response.status_code == 200
    assert response.get_json()["expiring_30d"] == 500

#successful get- no points expiring with 30 days
def test_points_expiring_after_30_days(client, app):
    with app.app_context():
        member_id = "88888888-8888-8888-8888-888888888888"
        create_test_member(member_id, "h" * 64)

        add_ledger_entry(
            member_id, "earn", 500, "TXN007",
            date.today() + timedelta(days=60)
        )

    response = client.get(f"{BASE_URL}/{member_id}/balance")
    assert response.status_code == 200
    assert response.get_json()["expiring_30d"] == 0

#check expired points are not included
def test_expired_points_not_in_balance(client, app):
    with app.app_context():
        member_id = "99999999-9999-9999-9999-999999999999"
        create_test_member(member_id, "i" * 64)

        add_ledger_entry(
            member_id, "earn", 500, "TXN008",
            date.today() - timedelta(days=1)
        )

    response = client.get(f"{BASE_URL}/{member_id}/balance")

    assert response.status_code == 200
    assert response.get_json()["balance"] == 0
    assert response.get_json()["expiring_30d"] == 0
