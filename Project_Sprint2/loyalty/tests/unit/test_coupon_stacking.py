from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4
import hashlib
from loyalty.extensions import db
from loyalty.models import Member, Coupon


def test_two_non_stackable_percent_coupons(client, app):
    member_id = str(uuid4())
    mobile_hash = hashlib.sha256(member_id.encode()).hexdigest()
    coupon1_code = f"STACK1_{uuid4().hex[:10]}"
    coupon2_code = f"STACK2_{uuid4().hex[:10]}"

    today = date.today()
    try:
        with app.app_context():
            member = Member(member_id=member_id,mobile_hash=mobile_hash,
                email_hash=None,tier="Silver")

            coupon1 = Coupon(code=coupon1_code, type="percent_off", value=Decimal("10"),
                stackable=False,
                valid_from=today - timedelta(days=1),
                valid_to=today + timedelta(days=1),
                max_total_uses=100,per_customer_limit=1)

            coupon2 = Coupon(
                code=coupon2_code,
                type="percent_off",
                value=Decimal("15"),
                stackable=False,
                valid_from=today - timedelta(days=1),
                valid_to=today + timedelta(days=1),
                max_total_uses=100,
                per_customer_limit=1
            )

            db.session.add_all([member, coupon1, coupon2])
            db.session.commit()

        response = client.post(
            "/api/v1/coupons/validate",
            json={
                "code": coupon1_code,
                "member_id": member_id,
                "basket_total_inr": 1000,
                "items": [
                    {
                        "sku_id": "SKU001",
                        "qty": 2,
                        "unit_price": 500
                    }
                ],
                "other_coupons": [coupon2_code]
            }
        )

        assert response.status_code == 422
        data = response.get_json()
        assert data["error"] == "stacking not allowed"

    finally:
        with app.app_context():
            db.session.query(Coupon).filter(
                Coupon.code.in_([coupon1_code, coupon2_code])
            ).delete(synchronize_session=False)

            db.session.query(Member).filter_by(member_id=member_id).delete()
            db.session.commit()
