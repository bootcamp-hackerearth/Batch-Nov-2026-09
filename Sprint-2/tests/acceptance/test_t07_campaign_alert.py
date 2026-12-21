
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from extensions import db
from loyalty.models.campaign import Campaign
from loyalty.models.points_ledger import PointsLedger


def test_t07_campaign_alert_threshold_acceptance(app, client):
    # Register a member.
    member_response = client.post(
        "/api/v1/members",
        json={"mobile": "9300000007"}
    )

    assert member_response.status_code == 201
    member_id = member_response.get_json()["member_id"]

    campaign_id = "T07-ALERT-CAMPAIGN"

    # Create a campaign with a budget of Rs. 100,000.
    with app.app_context():
        campaign = Campaign(
            campaign_id=campaign_id,
            budget_inr=Decimal("100000.00"),
            alert_threshold_pct=80,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )

        db.session.add(campaign)
        db.session.flush()

        # 320,000 points represent Rs. 80,000 liability.
        earn_entry = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="earn",
            points=320000,
            source_ref="T07-ALERT-EARN-001",
            campaign_id=campaign_id,
            expires_at=date.today() + timedelta(days=365)
        )

        db.session.add(earn_entry)
        db.session.commit()

    # Check the campaign liability API.
    response = client.get(
        f"/api/v1/campaigns/{campaign_id}/liability"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["budget_inr"] == 100000.0
    assert result["liability_inr"] == 80000.0
    assert result["percent_used"] == 80.0
    assert result["alert"] is True
