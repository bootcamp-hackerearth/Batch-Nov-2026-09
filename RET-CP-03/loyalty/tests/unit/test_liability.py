from datetime import datetime
from loyalty.models import PointsLedger, Campaign
from loyalty.domain.liability import calculate_campaign_liability

def test_trigger_alert():

    campaign = Campaign(campaign_id="C001",budget_inr=100000,
        start_date=datetime(2026, 1, 1),end_date=datetime(2026, 12, 31),
        alert_threshold_pct=80)

    earn_entries = [
        PointsLedger(entry_id="E001",member_id="M001",entry_type="earn",
                    points=320000,source_ref="T001",campaign_id="C001",
                    created_at=datetime.now())
                    ]

    result = calculate_campaign_liability(campaign=campaign,points_ledger=earn_entries,
        issued_coupons=[],coupon_redemptions=[])
    assert result["alert_triggered"] is True