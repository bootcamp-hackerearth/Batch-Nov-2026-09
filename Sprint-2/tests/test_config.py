
from datetime import date, timedelta
from uuid import uuid4

from loyalty.models.member import Member
from loyalty.models.campaign import Campaign
from loyalty.models.points_ledger import PointsLedger
from extensions import db


# Tests campaign liability calculation and missing campaigns.
def test_campaign_liability_at_alert_threshold(client, app):
    with app.app_context():
        member_id = str(uuid4())

        member = Member(
            member_id=member_id,
            mobile_hash=uuid4().hex
        )

        campaign = Campaign(
            campaign_id="TEST-CAMPAIGN-80",
            budget_inr=1000.00,
            alert_threshold_pct=80,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )

        earning = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="earn",
            points=3200,
            source_ref="TEST-CAMPAIGN-EARN-001",
            campaign_id="TEST-CAMPAIGN-80",
            expires_at=date.today() + timedelta(days=365)
        )

        db.session.add_all([member, campaign, earning])
        db.session.commit()

    response = client.get(
        "/api/v1/campaigns/TEST-CAMPAIGN-80/liability"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["liability_inr"] == 800.0
    assert result["budget_inr"] == 1000.0
    assert result["percent_used"] == 80.0
    assert result["alert"] is True


# Tests the response for an unknown campaign.
def test_unknown_campaign_returns_404(client):
    response = client.get(
        "/api/v1/campaigns/UNKNOWN-TEST-CAMPAIGN/liability"
    )

    assert response.status_code == 404
    assert response.get_json() == {
        "error": "Campaign not found"
    }
