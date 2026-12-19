from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4
import hashlib
from loyalty.extensions import db
from loyalty.models import Member, Campaign, PointsLedger

def test_campaign_alert_at_80_percent_liability(client, app):
    member_id = str(uuid4())
    mobile_hash = hashlib.sha256(member_id.encode()).hexdigest()
    campaign_id = f"ALERT_{uuid4().hex[:12]}"

    today = date.today()

    try:
        with app.app_context():
            member = Member(
                member_id=member_id,
                mobile_hash=mobile_hash,
                email_hash=None,
                tier="Silver"
            )

            campaign = Campaign(
                campaign_id=campaign_id,
                budget_inr=Decimal("100000.00"),
                alert_threshold_pct=80,
                start_date=today,
                end_date=today + timedelta(days=30)
            )

            earn_entry = PointsLedger(
                entry_id=str(uuid4()),
                member_id=member_id,
                entry_type="earn",
                points=320000,
                source_ref=f"T07_{uuid4().hex[:10]}",
                campaign_id=campaign_id,
                expires_at=today + timedelta(days=365)
            )

            db.session.add_all([member, campaign, earn_entry])
            db.session.commit()

        response = client.get(
            f"/api/v1/campaigns/{campaign_id}/liability"
        )

        assert response.status_code == 200

        data = response.get_json()

        assert float(data["budget_inr"]) == 100000.0
        assert float(data["liability_inr"]) == 80000.0
        assert float(data["percent_used"]) == 80.0
        assert data["alert"] is True

    finally:
        with app.app_context():
            db.session.query(PointsLedger).filter_by(
                campaign_id=campaign_id
            ).delete()

            db.session.query(Campaign).filter_by(
                campaign_id=campaign_id
            ).delete()

            db.session.query(Member).filter_by(
                member_id=member_id
            ).delete()

            db.session.commit()
