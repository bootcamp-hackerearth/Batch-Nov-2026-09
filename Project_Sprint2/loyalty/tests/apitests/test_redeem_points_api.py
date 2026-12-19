from datetime import date, timedelta
from loyalty.models import Member, PointsLedger
from loyalty.extensions import db

REDEEM_URL = "/api/v1/loyalty/redeem"
def create_member_with_points(points=500):
    member = Member(member_id="22222222-2222-2222-2222-222222222222",
        mobile_hash="c" * 64,email_hash=None,tier="Silver")
    db.session.add(member)
    db.session.flush()

    entry = PointsLedger(member_id=member.member_id,entry_type="earn",
        points=points, source_ref="INITIAL_EARN",
        expires_at=date.today() + timedelta(days=365)
    )
    db.session.add(entry)
    db.session.commit()

    return member.member_id

#successsful redeem
def test_redeem_valid_points(client, app):
    with app.app_context():
        member_id = create_member_with_points()

    response = client.post(REDEEM_URL,
        json={"member_id": member_id, "points": 200,"source_ref": "REDEEM001"}
    )
    assert response.status_code == 201
    assert response.get_json()["balance"] == 300

#unsuccesssful redeem - unknown member
def test_redeem_unknown_member(client):
    response = client.post(REDEEM_URL,
        json={
            "member_id": "99999999-9999-9999-9999-999999999999",
            "points": 200,"source_ref": "REDEEM002"
        }
    )
    assert response.status_code == 404

#unsuccesssful redeem - missing source_ref
def test_redeem_missing_fields(client):
    response = client.post(REDEEM_URL,
        json={"member_id": "22222222-2222-2222-2222-222222222222","points": 200}
    )
    assert response.status_code == 422

#unsuccesssful redeem - non-json request body
def test_redeem_invalid_json(client):
    response = client.post(REDEEM_URL,data="Invalid JSON",content_type="text/plain")
    assert response.status_code == 422

#unsuccesssful redeem - points < 200
def test_redeem_below_minimum_points(client, app):
    with app.app_context():
        member_id = create_member_with_points()

    response = client.post(REDEEM_URL,
        json={"member_id": member_id,"points": 150, "source_ref": "REDEEM003"}
    )
    assert response.status_code == 422

#unsuccesssful redeem - points%200 != 0
def test_redeem_points_not_multiple_of_50(client, app):
    with app.app_context():
        member_id = create_member_with_points()
    response = client.post(REDEEM_URL,
        json={
            "member_id": member_id,
            "points": 225,
            "source_ref": "REDEEM004"
        }
    )
    assert response.status_code == 422

#unsuccesssful redeem - insufficient points
def test_redeem_insufficient_balance(client, app):
    with app.app_context():
        member_id = create_member_with_points(200)
    response = client.post(REDEEM_URL,
        json={
            "member_id": member_id,
            "points": 500,
            "source_ref": "REDEEM005"
        }
    )
    assert response.status_code == 409

##unsuccesssful redeem - type(points)!=int
def test_redeem_points_as_string(client, app):
    with app.app_context():
        member_id = create_member_with_points()

    response = client.post(
        REDEEM_URL,
        json={"member_id": member_id, "points": "200","source_ref": "REDEEM006"}
    )
    assert response.status_code == 422

def test_redeem_creates_negative_ledger_entry(client, app):
    with app.app_context():
        member_id = create_member_with_points()

    response = client.post(REDEEM_URL,
        json={"member_id": member_id,"points": 200,"source_ref": "REDEEM008"}
    )
    assert response.status_code == 201

    with app.app_context():
        entry = PointsLedger.query.filter_by(member_id=member_id,
            source_ref="REDEEM008", entry_type="redeem").first()
        assert entry is not None
        assert entry.points == -200
        assert entry.expires_at is None
