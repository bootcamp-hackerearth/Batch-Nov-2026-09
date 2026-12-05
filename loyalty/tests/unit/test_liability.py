from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from domain.liability import calculate_campaign_liability, get_campaign_status
from domain.models import Campaign, Coupon, CouponRedemption, PointsLedger


def test_campaign_status_state_machine():
    camp = Campaign(
        campaign_id="CAMP-1",
        budget_inr=Decimal("100000"),
        start_date=date(2026, 11, 1),
        end_date=date(2026, 12, 1),
    )
    assert get_campaign_status(camp, today=date(2026, 10, 31)) == "planned"
    assert get_campaign_status(camp, today=date(2026, 11, 1)) == "live"
    assert get_campaign_status(camp, today=date(2026, 12, 1)) == "closed"


def test_calculate_campaign_liability_t07_and_frozen_closed():
    camp = Campaign(
        campaign_id="CAMP-1",
        budget_inr=Decimal("100000"),
        start_date=date(2026, 11, 1),
        end_date=date(2026, 12, 1),
    )
    m = uuid4()
    pts = PointsLedger(
        member_id=m, entry_type="earn", points=200000, source_ref="t1",
        campaign_id="CAMP-1", created_at=datetime(2026, 11, 5, tzinfo=timezone.utc),
        expires_at=date(2027, 11, 5),
    )
    coupon = Coupon(
        code="C1000", type="fixed_off", value=Decimal("1000"),
        valid_from=date(2026, 11, 1), valid_to=date(2026, 11, 30),
        max_total_uses=35, campaign_id="CAMP-1",
    )
    reds = [
        CouponRedemption(code="C1000", member_id=uuid4(), txn_id=uuid4(), value_applied=Decimal("1000"))
        for _ in range(5)
    ]

    # 200,000 * 0.25 = 50,000 + 30 * 1,000 = 30,000 => 80,000 (80% -> alert = True, T-07)
    res = calculate_campaign_liability(
        camp, entries=[pts], coupons=[coupon], redemptions=reds, as_of_date=date(2026, 11, 15)
    )
    assert res.points_liability_inr == Decimal("50000.00")
    assert res.coupon_liability_inr == Decimal("30000.00")
    assert res.liability_inr == Decimal("80000.00")
    assert res.percent_used == Decimal("80.00")
    assert res.alert is True

    # Under 80% threshold -> alert = False
    extra_red = CouponRedemption(code="C1000", member_id=uuid4(), txn_id=uuid4(), value_applied=Decimal("1000"))
    res_under = calculate_campaign_liability(
        camp, entries=[pts], coupons=[coupon], redemptions=[*reds, extra_red], as_of_date=date(2026, 11, 15)
    )
    assert res_under.liability_inr == Decimal("79000.00")
    assert res_under.alert is False

    # Closed campaign freezes liability at end_date
    res_closed = calculate_campaign_liability(
        camp, entries=[pts], coupons=[coupon], redemptions=reds, as_of_date=date(2028, 1, 1)
    )
    assert res_closed.status == "closed"
    assert res_closed.liability_inr == Decimal("80000.00")
