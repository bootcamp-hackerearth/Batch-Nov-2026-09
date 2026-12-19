from loyalty.models import Member
from loyalty.extensions import db

BASE_URL = "/api/v1/members"

def create_test_member(): #helper fn
    member = Member(member_id="11111111-1111-1111-1111-111111111111",
        mobile_hash="a" * 64, email_hash="b" * 64,
        tier="Silver"
    )
    db.session.add(member)
    db.session.commit()
    return member.member_id

#successful get - registered member
def test_get_existing_member(client, app):
    with app.app_context():
        member_id = create_test_member()

    response = client.get(f"{BASE_URL}/{member_id}")
    assert response.status_code == 200
    assert response.get_json()["member_id"] == member_id

#unsuccessful get - member doesn't exist
def test_get_non_existing_member(client):
    response = client.get(f"{BASE_URL}/99999999-9999-9999-9999-999999999999")
    assert response.status_code == 404
    assert response.get_json()["error"] == "Member not found"

#successful get - checking if balance, tier and creation date is present
def test_get_member_response_fields(client, app):
    with app.app_context():
        member_id = create_test_member()

    response = client.get(f"{BASE_URL}/{member_id}")
    data = response.get_json()

    assert response.status_code == 200
    assert "member_id" in data
    assert "tier" in data
    assert "created_at" in data

#successful get - check if correct member retrieved
def test_get_member_id_matches_requested_id(client, app):
    with app.app_context():
        member_id = create_test_member()
    response = client.get(f"{BASE_URL}/{member_id}")
    assert response.get_json()["member_id"] == member_id

#successful get - check personal info is not shared
def test_get_member_does_not_expose_hashes(client, app):
    with app.app_context():
        member_id = create_test_member()
    response = client.get(f"{BASE_URL}/{member_id}")
    data = response.get_json()
    assert "mobile_hash" not in data
    assert "email_hash" not in data
