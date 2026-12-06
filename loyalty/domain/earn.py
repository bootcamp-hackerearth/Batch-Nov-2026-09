"""F-01 / R-01 Earn points - the single implementation of the earn rule."""
import uuid
from datetime import datetime
from decimal import ROUND_FLOOR, Decimal

from config import POINTS_PER_100_INR
from domain.errors import InvalidInputError
from domain.ledger import calculate_expiry_date
from domain.utils import to_decimal
from models.points_ledger import PointsLedger


def calculate_earn_points_from_net(net_amount):
    """points = floor(net_amount / 100) x POINTS_PER_100_INR (R-01)."""
    net = to_decimal(net_amount, "net amount")
    if net < 0:
        raise InvalidInputError("net amount cannot be negative")
    blocks = (net / Decimal("100")).to_integral_value(rounding=ROUND_FLOOR)
    return int(blocks) * POINTS_PER_100_INR


def calculate_earn_points(grand_total, tax=0):
    """
    net amount = grand_total - tax  (grand_total is already after discounts
    and coupons), then points = floor(net / 100).
    """
    total = to_decimal(grand_total, "grand total")
    tax_amount = to_decimal(tax, "tax")
    if total < 0 or tax_amount < 0:
        raise InvalidInputError("amounts cannot be negative")
    if tax_amount > total:
        raise InvalidInputError("tax cannot exceed grand total")
    return calculate_earn_points_from_net(total - tax_amount)


def record_earn(
    ledger,
    member_id,
    grand_total,
    tax=0,
    source_ref=None,
    campaign_id=None,
    created_at=None,
):
    """
    Build the earn ledger entry (expires_at = earn date + 365 days).
    Idempotent on (member_id, source_ref): a repeat returns the existing
    entry with created=False (API: 200 instead of 201).
    The ledger is NOT modified - the caller appends result["entry"].
    """
    if source_ref is not None:
        for entry in ledger:
            if (
                entry.entry_type == "earn"
                and entry.member_id == member_id
                and entry.source_ref == source_ref
            ):
                return {"entry": entry, "points_earned": entry.points, "created": False}

    points = calculate_earn_points(grand_total, tax)
    if points == 0:
        return {"entry": None, "points_earned": 0, "created": False}

    created_at = created_at or datetime.now()
    entry = PointsLedger(
        entry_id=uuid.uuid4(),
        member_id=member_id,
        entry_type="earn",
        points=points,
        source_ref=source_ref,
        campaign_id=campaign_id,
        created_at=created_at,
        expires_at=calculate_expiry_date(created_at),
    )
    return {"entry": entry, "points_earned": points, "created": True}