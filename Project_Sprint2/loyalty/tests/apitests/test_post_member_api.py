import hashlib
from loyalty.extensions import db
from loyalty.models import Member

BASE_URL = "/api/v1/members"
#successful member registration with mobile no.
def test_register_member_with_mobile_only(client): 
    response = client.post(BASE_URL, json={"mobile": "9876543210"})

    assert response.status_code == 201
    data = response.get_json()
    assert data["tier"] == "Silver"
    assert data["message"] == "Member registered successfully"
    assert "member_id" in data

#successful member registration with mobile no. and email
def test_register_member_with_mobile_and_email(client):
    response = client.post(BASE_URL, 
                        json={"mobile": "9876543211","email": "user@example.com"})

    assert response.status_code == 201
    assert response.get_json()["tier"] == "Silver"

#unsuccessful member registration with len(mobile no.)<10
def test_register_member_with_invalid_mobile(client):
    response = client.post(BASE_URL,json={"mobile": "12345"})

    assert response.status_code == 422
    assert "error" in response.get_json()

#unsuccessful registration - no mobile no.
def test_register_member_without_mobile(client):
    response = client.post(BASE_URL, json={"email": "user@example.com"})
    assert response.status_code == 422

#unsuccessful registration - invalid email
def test_register_member_with_invalid_email(client):
    response = client.post(BASE_URL,
        json={"mobile": "9876543212", "email": "invalid-email"})
    assert response.status_code == 422

#non-json type request data
def test_register_member_with_non_json_body(client):
    response = client.post(BASE_URL, data="This is not JSON", content_type="text/plain")
    assert response.status_code == 422

#unsuccessful - registering same mobile twice
def test_register_member_with_duplicate_mobile(client):
    payload = {"mobile": "9876543213"}
    first_response = client.post(BASE_URL, json=payload)
    second_response = client.post(BASE_URL, json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.get_json()["error"] == "Member already registered"

#unsuccessful registration- passing mobile no. as int
def test_register_member_with_integer_mobile(client):
    response = client.post(BASE_URL,json={"mobile": 9876543214})
    assert response.status_code == 422

#successful registration- checking tier
def test_register_member_gets_silver_tier(client, app):
    response = client.post(BASE_URL, json={"mobile": "9876543215"})

    assert response.status_code == 201
    member_id = response.get_json()["member_id"]
    with app.app_context():
        member = db.session.get(Member, member_id)
        assert member is not None
        assert member.tier == "Silver"

#successful registration- checking if email and mobile no. correctly hashed
def test_register_member_stores_hashed_mobile_and_email(client, app):
    mobile = "9876543216"
    email = "user@example.com"

    response = client.post(BASE_URL, json={"mobile": mobile, "email": email})

    assert response.status_code == 201
    data = response.get_json()
    with app.app_context():
        member = db.session.get(Member, data["member_id"])

        assert member is not None
        assert member.mobile_hash == hashlib.sha256(mobile.encode()).hexdigest()
        assert member.email_hash == hashlib.sha256(email.encode()).hexdigest()

        assert mobile not in str(data)
        assert email not in str(data)
