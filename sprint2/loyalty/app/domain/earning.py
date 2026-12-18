from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.errors import UnprocessableError


class PointsCalculator:
    """F-01 / R-01: floor(net amount / 100) x points per 100 INR."""

    def __init__(self, points_per_100_inr: int = 1):
        self._rate = points_per_100_inr

    def points_for(self, net_amount: Decimal) -> int:
        if net_amount < 0:
            raise UnprocessableError("net amount cannot be negative",
                                     {"net_amount_inr": float(net_amount)})
        return int(net_amount // Decimal(100)) * self._rate


class ExpiryPolicy:
    """R-03: points expire a fixed number of days after they are earned."""

    def __init__(self, days: int = 365):
        self._days = days

    def expires_on(self, earn_date: date) -> date:
        return earn_date + timedelta(days=self._days)


@dataclass(frozen=True)
class EarnResult:
    points_earned: int
    balance: int
    created: bool            # False when the request was a repeat (or earned 0 points)

    def to_dict(self):
        return {"points_earned": self.points_earned, "balance": self.balance}