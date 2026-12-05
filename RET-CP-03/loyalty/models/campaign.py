#Task 6
class Campaign:
    def __init__(self, campaign_id, budget_inr, start_date, end_date,
                 alert_threshold_pct=80):
        self.campaign_id = campaign_id
        self.budget_inr = budget_inr
        self.alert_threshold_pct = alert_threshold_pct
        self.start_date = start_date
        self.end_date = end_date
