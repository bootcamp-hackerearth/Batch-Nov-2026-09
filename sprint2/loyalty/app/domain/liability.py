from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from app.domain.ledger import LedgerReplay

CENT = Decimal("0.01")


@dataclass(frozen=True)
class LiabilityReport:
    liability_inr: Decimal
    budget_inr: Decimal
    percent_used: Decimal
    alert: bool

    def to_dict(self):
        return {"liability_inr": float(self.liability_inr),
                "budget_inr": float(self.budget_inr),
                "percent_used": float(self.percent_used),
                "alert": self.alert}


class LiabilityAssessor:
    """F-08: liability = unredeemed points value + unredeemed coupon value."""

    def __init__(self, point_value_inr):
        self._point_value = Decimal(str(point_value_inr))

    def assess(self, campaign, ledgers_by_member: dict,
               unredeemed_coupon_inr, now: datetime) -> LiabilityReport:
        points = sum(
            LedgerReplay(entries).available_for_campaign(campaign.campaign_id, now)
            for entries in ledgers_by_member.values())

        liability = Decimal(points) * self._point_value + Decimal(str(unredeemed_coupon_inr))
        budget = Decimal(str(campaign.budget_inr))

        percent_used = (liability * 100 / budget).quantize(CENT, rounding=ROUND_HALF_UP)
        alert = liability * 100 >= budget * campaign.alert_threshold_pct   # exact, R-07

        return LiabilityReport(liability.quantize(CENT, rounding=ROUND_HALF_UP),
                               budget.quantize(CENT, rounding=ROUND_HALF_UP),
                               percent_used, alert)