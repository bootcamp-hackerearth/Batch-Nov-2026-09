"""Campaign budget model for RET-CP-03."""

from datetime import date
from math import isfinite

from loyalty.config import ALERT_THRESHOLD_PCT
from loyalty.domain.liability import calculate_liability


class Campaign:
    """Represents a promotional campaign."""

    def __init__(
        self,
        campaign_id,
        budget_inr,
        start_date,
        end_date,
        alert_threshold_pct=ALERT_THRESHOLD_PCT
    ):
        self.campaign_id = campaign_id
        self.budget_inr = budget_inr
        self.alert_threshold_pct = alert_threshold_pct
        self.start_date = start_date
        self.end_date = end_date

        self.status = "planned"
        self._frozen_liability = None

    def validate_attributes(self) -> None:

        if not self.campaign_id.strip():
            raise ValueError("Campaign ID is required")

        if (
            not isfinite(self.budget_inr)
            or self.budget_inr <= 0
        ):
            raise ValueError(
                "Budget must be greater than zero"
            )

        if self.start_date >= self.end_date:
            raise ValueError("Invalid campaign dates")

        if not 0 < self.alert_threshold_pct <= 100:
            raise ValueError("Invalid alert threshold")

    @classmethod
    def create(
        cls,
        campaign_id: str,
        budget_inr: float,
        start_date: date,
        end_date: date,
        alert_threshold_pct: float = ALERT_THRESHOLD_PCT
    ) -> "Campaign":

        campaign = cls(
            campaign_id,
            budget_inr,
            start_date,
            end_date,
            alert_threshold_pct
        )

        campaign.validate_attributes()

        return campaign

    def update_status(
        self,
        today: date,
        unredeemed_points: int = 0,
        unredeemed_coupon_value: float = 0
    ) -> str:

        if self.status == "closed":
            return self.status

        if today >= self.end_date:

            self._frozen_liability = (
                self.liability_report(
                    unredeemed_points,
                    unredeemed_coupon_value
                )
            )

            self.status = "closed"

        elif today >= self.start_date:
            self.status = "live"

        return self.status

    def liability_report(
        self,
        unredeemed_points: int,
        unredeemed_coupon_value: float
    ) -> dict:

        if self._frozen_liability is not None:
            return self._frozen_liability.copy()

        result = calculate_liability(
            unredeemed_points,
            unredeemed_coupon_value,
            self.budget_inr
        )

        result["campaign_id"] = self.campaign_id

        result["alert"] = (
            result["liability_inr"] * 100
            >= self.budget_inr * self.alert_threshold_pct
        )

        return result

    def __str__(self) -> str:

        return (
            f"Campaign: {self.campaign_id}, "
            f"Status: {self.status}, "
            f"Budget: Rs. {self.budget_inr}"
        )

    def __repr__(self) -> str:

        return (
            f"Campaign(campaign_id={self.campaign_id!r}, "
            f"budget_inr={self.budget_inr}, "
            f"status={self.status!r})"
        )