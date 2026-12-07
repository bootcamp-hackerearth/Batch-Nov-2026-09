
from datetime import date
from decimal import Decimal

from loyalty.domain.models import Campaign
from loyalty.domain.liability import calculate_campaign_liability


def sample_campaign():
    return Campaign(
        campaign_id="CAMP001",
        budget_inr=Decimal("10000"),
        alert_threshold_pct=80,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31)
    )


def sample_earn_entries():
    return [
        {
            "entry_type": "earn",
            "campaign_id": "CAMP001",
            "points": 500,
            "used_points": 100,
            "expires_at": date(2027, 12, 1)
        },
        {
            "entry_type": "earn",
            "campaign_id": "CAMP001",
            "points": 200,
            "used_points": 0,
            "expires_at": date(2027, 12, 5)
        },
        {
            "entry_type": "earn",
            "campaign_id": "CAMP002",
            "points": 300,
            "used_points": 0,
            "expires_at": date(2027, 12, 10)
        }
    ]


def sample_issued_coupons():
    return [
        {
            "code": "SAVE100",
            "campaign_id": "CAMP001",
            "value": Decimal("100"),
            "redeemed": False
        },
        {
            "code": "SAVE50",
            "campaign_id": "CAMP001",
            "value": Decimal("50"),
            "redeemed": True
        },
        {
            "code": "SAVE200",
            "campaign_id": "CAMP002",
            "value": Decimal("200"),
            "redeemed": False
        }
    ]


def test_calculate_campaign_liability():
    result = calculate_campaign_liability(
        sample_campaign(),
        sample_earn_entries(),
        sample_issued_coupons(),
        date(2026, 12, 15)
    )

    assert result["unredeemed_points"] == 600
    assert result["points_liability"] == Decimal("150.00")
    assert result["coupon_liability"] == Decimal("100")
    assert result["total_liability"] == Decimal("250.00")


def test_expired_points_are_not_included():
    entries = sample_earn_entries()

    entries.append({
        "entry_type": "earn",
        "campaign_id": "CAMP001",
        "points": 400,
        "used_points": 0,
        "expires_at": date(2026, 12, 10)
    })

    result = calculate_campaign_liability(
        sample_campaign(),
        entries,
        sample_issued_coupons(),
        date(2026, 12, 15)
    )

    assert result["unredeemed_points"] == 600


def test_budget_alert():
    campaign = sample_campaign()
    campaign.budget_inr = Decimal("200")

    result = calculate_campaign_liability(
        campaign,
        sample_earn_entries(),
        sample_issued_coupons(),
        date(2026, 12, 15)
    )

    assert result["total_liability"] == Decimal("250.00")
    assert result["budget_alert"] is True


def test_budget_alert_not_triggered():
    result = calculate_campaign_liability(
        sample_campaign(),
        sample_earn_entries(),
        sample_issued_coupons(),
        date(2026, 12, 15)
    )

    assert result["budget_alert"] is False
