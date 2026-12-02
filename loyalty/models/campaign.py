from datetime import date
import uuid


class Campaign:

    def __init__(
        self,
        campaign_id=None,
        budget_inr=0,
        alert_threshold_pct=80,
        start_date=None,
        end_date=None
    ):
        self.campaign_id = campaign_id or uuid.uuid4()
        self.budget_inr = budget_inr
        self.alert_threshold_pct = alert_threshold_pct
        self.start_date = start_date
        self.end_date = end_date