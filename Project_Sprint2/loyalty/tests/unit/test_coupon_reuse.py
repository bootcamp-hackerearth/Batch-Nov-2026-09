from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4
import hashlib
from loyalty.extensions import db
from loyalty.models import Member, Campaign, Coupon, CouponRedemption

def test_t04_coupon_reuse(client, app):
    """Verify that a customer cannot reuse a coupon beyond limit."""
    member_id = str(uuid4())
    campaign_id = f"T04_{uuid4().hex[:12]}"
    coupon_code = f"T04_{uuid4().hex[:12]}"

    mobile_hash = hashlib.sha256(member_id.encode()).hexdigest()
    today = date.today()

    try:
        # Arrange: create campaign, member and coupon
        with app.app_context():

            campaign = Campaign(
                campaign_id=campaign_id,
                budget_inr=Decimal("100000.00"),
                alert_threshold_pct=80,
                start_date=today - timedelta(days=1),
                end_date=today + timedelta(days=365)
            )

            member = Member(
                member_id=member_id,
                mobile_hash=mobile_hash,
                email_hash=None,
                tier="Silver"
            )

            db.session.add_all([campaign, member])
            db.session.flush()

            coupon = Coupon(
                code=coupon_code,
                type="percent_off",
                value=Decimal("10"),
                valid_from=today - timedelta(days=1),
                valid_to=today + timedelta(days=365),
                max_total_uses=100,
                per_customer_limit=1,
                stackable=False,
                campaign_id=campaign_id
            )

            db.session.add(coupon)
            db.session.flush()

            # Record the first successful coupon redemption
            redemption = CouponRedemption(
                id=str(uuid4()),
                code=coupon_code,
                member_id=member_id,
                txn_id="T04_TXN_001",
                value_applied=Decimal("100.00")
            )

            db.session.add(redemption)
            db.session.commit()

        # Act: validate the same coupon for another transaction
        response = client.post(
            "/api/v1/coupons/validate",
            json={
                "code": coupon_code,
                "member_id": member_id,
                "basket_total_inr": 1000,
                "items": [
                    {
                        "sku_id": "SKU001",
                        "qty": 2,
                        "unit_price": 500
                    }
                ],
                "other_coupons": []
            }
        )

        # Assert: second use must be rejected
        assert response.status_code == 200

        data = response.get_json()
        assert data["valid"] is False
        assert float(data["discount_inr"]) == 0
        assert data["reason"] == "limit reached"

    finally:
        # Clean up test data
        with app.app_context():

            db.session.query(CouponRedemption).filter_by(
                code=coupon_code
            ).delete()

            db.session.query(Coupon).filter_by(
                code=coupon_code
            ).delete()

            db.session.query(Campaign).filter_by(
                campaign_id=campaign_id
            ).delete()

            db.session.query(Member).filter_by(
                member_id=member_id
            ).delete()

            db.session.commit()
