
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from loyalty.domain.models import CouponRedemption


def test_coupon_redemption_creation():
    redemption = CouponRedemption(
        id=UUID("33333333-3333-3333-3333-333333333333"),
        code="SAVE20",
        member_id=UUID("11111111-1111-1111-1111-111111111111"),
        txn_id=UUID("44444444-4444-4444-4444-444444444444"),
        value_applied=Decimal("50.00"),
        redeemed_at=datetime(2026, 12, 3, 10, 30)
    )

    assert redemption.id == UUID(
        "33333333-3333-3333-3333-333333333333"
    )
    assert redemption.code == "SAVE20"
    assert redemption.member_id == UUID(
        "11111111-1111-1111-1111-111111111111"
    )
    assert redemption.txn_id == UUID(
        "44444444-4444-4444-4444-444444444444"
    )
    assert redemption.value_applied == Decimal("50.00")
    assert redemption.redeemed_at == datetime(2026, 12, 3, 10, 30)

