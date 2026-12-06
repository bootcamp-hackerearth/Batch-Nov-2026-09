
"""Campaign budget model for RET-CP-03."""

from loyalty.config import ALERT_THRESHOLD_PCT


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
