import math
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional, Tuple
from uuid import UUID

from domain.models import PointsLedger

POINTS_PER_100_INR = 1
EXPIRY_DAYS = 365


def earn_points(
    member_id: UUID,
    source_ref: str,
    net_amount_inr: Decimal,
    campaign_id: Optional[str] = None,
    as_of: Optional[datetime] = None,
) -> Tuple[int, Optional[PointsLedger]]:
    
    if net_amount_inr < Decimal("0"):
        raise ValueError("net_amount_inr cannot be negative.")

    now = as_of or datetime.now(timezone.utc)
    points_earned = math.floor(net_amount_inr / Decimal("100")) * POINTS_PER_100_INR

    if points_earned == 0:
        return 0, None

    entry = PointsLedger(
        member_id=member_id,
        entry_type="earn",
        points=points_earned,
        source_ref=source_ref,
        campaign_id=campaign_id,
        created_at=now,
        expires_at=(now + timedelta(days=EXPIRY_DAYS)).date(),
    )
    return points_earned, entry
###############################

if __name__ == "__main__":
    from uuid import uuid4

    pts, entry = earn_points(uuid4(), "ORD-1001", Decimal("1250.00"))
    print(f"Points Earned: {pts} | Expires: {entry.expires_at}")