from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from domain.coupons import (
    BasketItem,
    CouponRedemptionError,
    StackingError,
    calculate_coupon_discount,
    get_coupon_status,
    redeem_coupon,
    validate_coupon,
    validate_coupon_stacking,
    validate_transaction_stacking,
)
from domain.models import Coupon, CouponRedemption


def _sample_coupons():
    c_pct = Coupon(
        code="PCT10", type="percent_off", value=Decimal("10"),
        valid_from=date(2026, 11, 1), valid_to=date(2026, 11, 30),
        max_total_uses=2, campaign_id="CAMP-1",
    )
    c_fix = Coupon(
        code="FIX200", type="fixed_off", value=Decimal("200"),
        valid_from=date(2026, 11, 1), valid_to=date(2026, 11, 30),
        max_total_uses=5, campaign_id="CAMP-1",
    )
    c_bxgy = Coupon(
        code="B2G1", type="buy_x_get_y", value=Decimal("2"),
        valid_from=date(2026, 11, 1), valid_to=date(2026, 11, 30),
        max_total_uses=5, stackable=True, campaign_id="CAMP-1",
    )
    return c_pct, c_fix, c_bxgy


def test_coupon_status_state_machine():
    c_pct, _, _ = _sample_coupons()
    assert get_coupon_status(c_pct, today=date(2026, 10, 31)) == "draft"
    assert get_coupon_status(c_pct, today=date(2026, 11, 1)) == "active"
    assert get_coupon_status(c_pct, today=date(2026, 11, 30)) == "active"
    assert get_coupon_status(c_pct, today=date(2026, 12, 1)) == "expired"

    reds = [
        CouponRedemption(code="PCT10", member_id=uuid4(), txn_id=uuid4(), value_applied=Decimal("100")),
        CouponRedemption(code="PCT10", member_id=uuid4(), txn_id=uuid4(), value_applied=Decimal("100")),
    ]
    assert get_coupon_status(c_pct, redemptions=reds, today=date(2026, 11, 15)) == "exhausted"


def test_calculate_coupon_discount_all_types():
    c_pct, c_fix, c_bxgy = _sample_coupons()
    assert calculate_coupon_discount(c_pct, Decimal("1250")) == Decimal("125.00")
    assert calculate_coupon_discount(c_fix, Decimal("150")) == Decimal("150.00")

    items = [BasketItem("SKU1", 2, Decimal("400")), BasketItem("SKU2", 1, Decimal("120"))]
    assert calculate_coupon_discount(c_bxgy, Decimal("920"), items=items) == Decimal("120.00")
    mixed_items = [
        BasketItem("SKU1", 1, Decimal("100")),
        BasketItem("SKU2", 2, Decimal("300")),
        BasketItem("SKU3", 3, Decimal("500")),
    ]
    assert calculate_coupon_discount(c_bxgy, Decimal("2200"), items=mixed_items) == Decimal("400.00")
    assert calculate_coupon_discount(c_bxgy, Decimal("920"), items=[]) == Decimal("0.00")


def test_validate_coupon_all_checks_t04_t05_r06():
    m1, m2 = uuid4(), uuid4()
    c_pct, c_fix, c_bxgy = _sample_coupons()

    # R-06 inclusive valid_from & valid_to
    assert validate_coupon(c_pct, m1, Decimal("1000"), today=date(2026, 11, 1)).valid is True
    assert validate_coupon(c_pct, m1, Decimal("1000"), today=date(2026, 11, 30)).valid is True
    assert validate_coupon(c_pct, m1, Decimal("1000"), today=date(2026, 10, 31)).reason == "expired"
    assert validate_coupon(c_pct, m1, Decimal("1000"), today=date(2026, 12, 1)).reason == "expired"

    # Minimum basket
    assert (
        validate_coupon(c_pct, m1, Decimal("500"), min_basket_inr=Decimal("1000"), today=date(2026, 11, 15)).reason
        == "minimum basket not met"
    )

    # T-04 per_customer_limit
    red1 = CouponRedemption(code="PCT10", member_id=m1, txn_id=uuid4(), value_applied=Decimal("100"))
    t04 = validate_coupon(c_pct, m1, Decimal("1000"), redemptions=[red1], today=date(2026, 11, 15))
    assert t04.valid is False and t04.reason == "limit reached"

    # Exhausted
    red2 = CouponRedemption(code="PCT10", member_id=m2, txn_id=uuid4(), value_applied=Decimal("100"))
    exhausted = validate_coupon(c_pct, uuid4(), Decimal("1000"), redemptions=[red1, red2], today=date(2026, 11, 15))
    assert exhausted.valid is False and exhausted.reason == "exhausted"

    # T-05 stacking
    t05 = validate_coupon(c_pct, m1, Decimal("1000"), other_coupons=[c_fix], today=date(2026, 11, 15))
    assert t05.valid is False and t05.reason == "stacking not allowed"

    # Stackable coupon allowed with non-stackable coupon
    ok_stack = validate_coupon(c_pct, m1, Decimal("1000"), other_coupons=[c_bxgy], today=date(2026, 11, 15))
    assert ok_stack.valid is True and ok_stack.discount_inr == Decimal("100.00")


def test_stacking_helpers_and_redeem_coupon():
    m1, m2 = uuid4(), uuid4()
    c_pct, c_fix, c_bxgy = _sample_coupons()

    assert validate_coupon_stacking(c_pct, [c_fix]) is False
    assert validate_coupon_stacking(c_pct, [c_pct]) is False
    assert validate_coupon_stacking(c_pct, [c_bxgy]) is True

    validate_transaction_stacking([c_pct, c_bxgy], points_redemption_count=1)
    with pytest.raises(StackingError):
        validate_transaction_stacking([c_pct, c_fix], points_redemption_count=1)
    with pytest.raises(StackingError):
        validate_transaction_stacking([c_pct], points_redemption_count=2)

    txn = uuid4()
    red = redeem_coupon(c_pct, m1, txn, Decimal("100"), today=date(2026, 11, 15))
    with pytest.raises(CouponRedemptionError):
        redeem_coupon(c_pct, m2, txn, Decimal("100"), redemptions=[red], today=date(2026, 11, 15))
    with pytest.raises(CouponRedemptionError):
        redeem_coupon(c_pct, m1, uuid4(), Decimal("100"), redemptions=[red], today=date(2026, 11, 15))
    with pytest.raises(StackingError):
        redeem_coupon(
            c_fix, m2, txn, Decimal("200"), redemptions=[red],
            today=date(2026, 11, 15), coupons_by_code={"PCT10": c_pct, "FIX200": c_fix},
        )
