"""F-08 / R-07 Liability and budget alert (domain/liability.py)."""
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from domain.errors import InvalidInputError
from domain.liability import (
    calculate_budget_usage,
    calculate_campaign_liability,
    calculate_coupon_liability,
    calculate_points_liability,
    calculate_unredeemed_points,
    unvalued_coupon_codes,
)
from models.campaign import Campaign
from models.coupon import Coupon
from models.coupon_redemption import CouponRedemption
from models.points_ledger import PointsLedger

NOW = datetime(2026, 12, 5, 12, 0)


@pytest.fixture
def campaign():
    return Campaign(campaign_id="campaign1", budget_inr=10000, alert_threshold_pct=80)


def earn(points, days_ago, campaign="campaign1", member="member1", **kw):
    return PointsLedger(member_id=member, entry_type="earn", points=points,
                        campaign_id=campaign, created_at=NOW - timedelta(days=days_ago), **kw)


def movement(kind, points, days_ago, member="member1", **kw):
    return PointsLedger(member_id=member, entry_type=kind, points=points,
                        created_at=NOW - timedelta(days=days_ago), **kw)


def fixed(code="SAVE100", value=100, campaign="campaign1", **kw):
    return Coupon(code=code, type="fixed_off", value=value, campaign_id=campaign, **kw)


def redemption(code="SAVE100", value=40, member="member1", txn="T1"):
    return CouponRedemption(code=code, member_id=member, txn_id=txn, value_applied=value)


# ---- unredeemed points --------------------------------------------------------------------------------
def test_points_without_redemption():
    assert calculate_unredeemed_points("campaign1", [earn(1000, 10)], NOW) == 1000


def test_points_liability_value():
    assert calculate_points_liability("campaign1", [earn(1000, 10)], NOW) == Decimal("250.00")


def test_redemption_reduces_points():
    ledger = [earn(1000, 10), movement("redeem", -400, 5)]
    assert calculate_unredeemed_points("campaign1", ledger, NOW) == 600


def test_fifo_redemption():
    ledger = [earn(500, 20), earn(1000, 10), movement("redeem", -600, 5)]
    assert calculate_unredeemed_points("campaign1", ledger, NOW) == 900


def test_ledger_order_does_not_matter():
    ledger = [movement("redeem", -600, 5), earn(1000, 10), earn(500, 20)]
    assert calculate_unredeemed_points("campaign1", ledger, NOW) == 900


def test_redemption_only_affects_same_member():
    ledger = [earn(1000, 10), movement("redeem", -500, 5, member="member2")]
    assert calculate_unredeemed_points("campaign1", ledger, NOW) == 1000


def test_points_without_expires_at_expire_after_365_days():
    assert calculate_unredeemed_points("campaign1", [earn(1000, 400)], NOW) == 0
    assert calculate_unredeemed_points("campaign1", [earn(1000, 364)], NOW) == 1000


def test_custom_expiry_date_excludes_points():
    assert calculate_unredeemed_points("campaign1", [earn(1000, 10, expires_at=NOW - timedelta(days=1))], NOW) == 0


def test_points_expiring_exactly_now_are_excluded():
    assert calculate_unredeemed_points("campaign1", [earn(1000, 10, expires_at=NOW)], NOW) == 0


def test_expiry_entry_reduces_points():
    e = earn(1000, 10)
    expiry = movement("expire", -300, 1, source_ref=str(e.entry_id))
    assert calculate_unredeemed_points("campaign1", [e, expiry], NOW) == 700


def test_reverse_entries_reduce_points():
    ledger = [earn(1000, 10), movement("reverse", -1000, 5)]
    assert calculate_unredeemed_points("campaign1", ledger, NOW) == 0
    assert calculate_points_liability("campaign1", ledger, NOW) == 0


def test_points_from_other_campaign_excluded():
    ledger = [earn(1000, 10), earn(500, 10, campaign="campaign2")]
    assert calculate_unredeemed_points("campaign1", ledger, NOW) == 1000


def test_redemption_allocated_across_campaigns_fifo():
    ledger = [earn(500, 20), earn(1000, 10, campaign="campaign2"), movement("redeem", -600, 5)]
    assert calculate_unredeemed_points("campaign1", ledger, NOW) == 0
    assert calculate_unredeemed_points("campaign2", ledger, NOW) == 900


def test_future_entries_are_ignored():
    assert calculate_unredeemed_points("campaign1", [earn(1000, -5)], NOW) == 0


def test_ledger_is_not_modified():
    ledger = [earn(1000, 10), movement("redeem", -400, 5)]
    calculate_unredeemed_points("campaign1", ledger, NOW)
    assert len(ledger) == 2


# ---- coupon liability ---------------------------------------------------------------------------------------
def test_coupon_liability_without_redemptions():
    assert calculate_coupon_liability("campaign1", [fixed()], [], NOW) == Decimal("100")


def test_unlimited_coupon_counts_as_one_issued_coupon():
    assert calculate_coupon_liability("campaign1", [fixed(max_total_uses=None)], [], NOW) == Decimal("100")


def test_issued_units_are_max_total_uses():
    assert calculate_coupon_liability("campaign1", [fixed(max_total_uses=10)], [], NOW) == Decimal("1000")


def test_each_use_releases_one_issued_coupon_regardless_of_value_applied():
    coupon = fixed(max_total_uses=3)
    uses = [redemption(value=40, txn="T1")]
    assert calculate_coupon_liability("campaign1", [coupon], uses, NOW) == Decimal("200")


def test_fully_used_coupon_has_no_liability_even_if_applied_value_was_lower():
    assert calculate_coupon_liability("campaign1", [fixed(max_total_uses=1)], [redemption(value=40)], NOW) == 0


def test_coupon_liability_cannot_be_negative():
    uses = [redemption(txn="T1"), redemption(txn="T2", member="m2")]
    assert calculate_coupon_liability("campaign1", [fixed(max_total_uses=1)], uses, NOW) == 0


def test_expired_coupon_is_not_owed():
    coupon = fixed(valid_to=date(2026, 12, 4))
    assert calculate_coupon_liability("campaign1", [coupon], [], NOW) == 0
    assert calculate_coupon_liability("campaign1", [fixed(valid_to=date(2026, 12, 5))], [], NOW) == 100


def test_other_campaign_coupon_excluded():
    assert calculate_coupon_liability("campaign1", [fixed(campaign="campaign2")], [], NOW) == 0


def test_other_codes_redemptions_do_not_release_this_coupon():
    uses = [redemption(code="OTHER")]
    assert calculate_coupon_liability("campaign1", [fixed(max_total_uses=2)], uses, NOW) == Decimal("200")


def test_percent_and_buy_x_get_y_coupons_do_not_crash_and_count_zero():
    pct = Coupon(code="P", type="percent_off", value=10, campaign_id="campaign1")
    bxgy = Coupon(code="B", type="buy_x_get_y", value={"buy": 1, "get": 1}, campaign_id="campaign1")
    assert calculate_coupon_liability("campaign1", [pct, bxgy], [], NOW) == 0
    assert unvalued_coupon_codes("campaign1", [pct, bxgy, fixed()]) == ["P", "B"]


def test_estimated_values_can_value_percent_coupons():
    pct = Coupon(code="P", type="percent_off", value=10, campaign_id="campaign1", max_total_uses=4)
    assert calculate_coupon_liability("campaign1", [pct], [], NOW, estimated_values={"P": 30}) == Decimal("120")
    assert unvalued_coupon_codes("campaign1", [pct], {"P": 30}) == []


def test_negative_coupon_value_rejected():
    with pytest.raises(InvalidInputError):
        calculate_coupon_liability("campaign1", [fixed(value=-5)], [], NOW)


# ---- campaign total -------------------------------------------------------------------------------------------------
def test_campaign_liability():
    total = calculate_campaign_liability("campaign1", [earn(1000, 10)], [fixed()], [], NOW)
    assert total == Decimal("350.00")      # 250 points + 100 coupon


def test_campaign_liability_with_mixed_coupon_types_does_not_crash():
    pct = Coupon(code="P", type="percent_off", value=10, campaign_id="campaign1")
    total = calculate_campaign_liability("campaign1", [earn(400, 1)], [pct, fixed(max_total_uses=2)], [], NOW)
    assert total == Decimal("300.00")      # 100 points + 2 x 100 coupons


def test_empty_campaign_has_zero_liability():
    assert calculate_campaign_liability("none", [], [], [], NOW) == 0


# ---- budget usage and alert (R-07) -------------------------------------------------------------------------------------
@pytest.mark.parametrize("liability, pct, alert", [(5000, 50, False), (7999, Decimal("79.99"), False),
                                                   (8000, 80, True), (9000, 90, True), (12000, 120, True)])
def test_budget_usage_and_alert(campaign, liability, pct, alert):
    result = calculate_budget_usage(Decimal(liability), campaign)
    assert result["usage_percentage"] == pct and result["percent_used"] == pct
    assert result["alert"] is alert


def test_t07_80000_of_100000_alerts():
    result = calculate_budget_usage(80000, Campaign(budget_inr=100000))
    assert result["alert"] is True


def test_result_contains_api_and_legacy_keys():
    result = calculate_budget_usage(8000, Campaign(budget_inr=10000))
    assert result["liability_inr"] == result["liability"] == Decimal("8000")
    assert result["budget_inr"] == result["budget"] == Decimal("10000")


def test_threshold_defaults_to_80_when_not_set():
    assert calculate_budget_usage(8000, Campaign(budget_inr=10000, alert_threshold_pct=None))["alert"] is True
    assert calculate_budget_usage(7999, Campaign(budget_inr=10000, alert_threshold_pct=None))["alert"] is False


def test_custom_threshold():
    assert calculate_budget_usage(5000, Campaign(budget_inr=10000, alert_threshold_pct=50))["alert"] is True


def test_boundary_is_exact_with_fractions():
    assert calculate_budget_usage(Decimal("266.66"), Campaign(budget_inr=Decimal("333.33")))["alert"] is False
    assert calculate_budget_usage(Decimal("266.664"), Campaign(budget_inr=Decimal("333.33")))["alert"] is True


@pytest.mark.parametrize("budget", [0, -1, "abc", None])
def test_invalid_budget_rejected(budget):
    with pytest.raises(ValueError):
        calculate_budget_usage(100, Campaign(budget_inr=budget))


def test_negative_liability_rejected(campaign):
    with pytest.raises(InvalidInputError):
        calculate_budget_usage(-100, campaign)


@pytest.mark.parametrize("threshold", [110, -1, 100.5])
def test_invalid_threshold_rejected(threshold):
    with pytest.raises(InvalidInputError):
        calculate_budget_usage(5000, Campaign(budget_inr=10000, alert_threshold_pct=threshold))
