
from datetime import date
from decimal import Decimal

from loyalty.domain.models import Campaign


def test_campaign_creation():
    campaign = Campaign(
        campaign_id="CAMP004",
        budget_inr=Decimal("100000"),
        alert_threshold_pct=80,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31)
    )

    assert campaign.campaign_id == "CAMP004"
    assert campaign.budget_inr == Decimal("100000")
    assert campaign.alert_threshold_pct == 80
    assert campaign.start_date == date(2026, 12, 1)
    assert campaign.end_date == date(2026, 12, 31)
