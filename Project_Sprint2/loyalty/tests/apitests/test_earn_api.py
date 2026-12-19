from datetime import date, timedelta
from loyalty.extensions import db
from loyalty.models import Member, PointsLedger

BASE_URL = "/api/v1/loyalty/earn"
def create_test_member(): #helper fn
    member = Member(member_id="11111111-1111-1111-1111-111111111111",
        mobile_hash="a" * 64,email_hash=None,tier="Silver")
    db.session.add(member)
    db.session.commit()
    return member.member_id

#successful earn points
def test_earn_points_success(client, app):
    with app.app_context():
        member_id = create_test_member()

    response = client.post(BASE_URL,
        json={"member_id": member_id,"source_ref": "TXN001","net_amount_inr": 1250}
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["points_earned"] == 12
    assert data["balance"] == 12

#unsuccessful earn - member not registered
def test_earn_points_unknown_member(client):
    response = client.post(BASE_URL,
        json={
            "member_id": "99999999-9999-9999-9999-999999999999",
            "source_ref": "TXN002",
            "net_amount_inr": 1000
        }
    )
    assert response.status_code == 404

#unsuccessful earn - source ref. absent
def test_earn_points_missing_fields(client):
    response = client.post(BASE_URL,
        json={
            "member_id": "11111111-1111-1111-1111-111111111111",
            "net_amount_inr": 1000
        }
    )
    assert response.status_code == 422

#unsuccessful earn - non-json data
def test_earn_points_invalid_json(client):
    response = client.post(BASE_URL, data="Invalid JSON", content_type="text/plain")
    assert response.status_code == 422

#unsuccessful earn- negative earn points
def test_earn_points_negative_amount(client, app):
    with app.app_context():
        member_id = create_test_member()

    response = client.post(BASE_URL,
        json={"member_id": member_id, "source_ref": "TXN003", "net_amount_inr": -500})
    assert response.status_code == 422

#unsuccessful earn - amount not int
def test_earn_points_invalid_amount(client, app):
    with app.app_context():
        member_id = create_test_member()

    response = client.post(BASE_URL,
        json={"member_id": member_id,"source_ref": "TXN004","net_amount_inr": "invalid"}
        )
    assert response.status_code == 422

#successful earn once- next time, same source_ref: points not added
def test_earn_points_duplicate_transaction(client, app):
    with app.app_context():
        member_id = create_test_member()

    payload = {"member_id": member_id, "source_ref": "TXN005","net_amount_inr": 1000}
    first_response = client.post(BASE_URL, json=payload)
    second_response = client.post(BASE_URL, json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 200
    assert second_response.get_json()["points_earned"] == 10
    assert second_response.get_json()["balance"] == 10

#0 points earned
def test_earn_points_below_100(client, app):
    with app.app_context():
        member_id = create_test_member()
    response = client.post(BASE_URL,
        json={"member_id": member_id, "source_ref": "TXN006", "net_amount_inr": 50}
    )

    assert response.status_code == 201
    assert response.get_json()["points_earned"] == 0
    assert response.get_json()["balance"] == 0

#successful earn- checking successful balance update
def test_earn_points_balance_is_correct(client, app):
    with app.app_context():
        member_id = create_test_member()
    client.post(BASE_URL,
        json={"member_id": member_id, "source_ref": "TXN007","net_amount_inr": 1000}
    )
    response = client.post(BASE_URL,
        json={"member_id": member_id, "source_ref": "TXN008","net_amount_inr": 2000}
    )

    assert response.status_code == 201
    assert response.get_json()["points_earned"] == 20
    assert response.get_json()["balance"] == 30

#successful earn - checking correct expiry date 
def test_earn_points_expiry_date(client, app):
    with app.app_context():
        member_id = create_test_member()

    response = client.post(BASE_URL,
        json={"member_id": member_id,"source_ref": "TXN009","net_amount_inr": 1000}
    )
    assert response.status_code == 201

    with app.app_context():
        entry = PointsLedger.query.filter_by(member_id=member_id,source_ref="TXN009",
                                            entry_type="earn").first()
        assert entry is not None
        assert entry.expires_at == date.today() + timedelta(days=365)
