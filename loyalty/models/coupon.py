from datetime import datetime
import uuid


class Coupon:

    def __init__(
        self,
        code=None,
        type=None,
        value=0,
        valid_from=None,
        valid_to=None,
        max_total_uses=None,
        per_customer_limit=None,
        stackable=False,
        campaign_id=None
    ):
        self.code = code
        self.type = type
        self.value = value
        self.valid_from = valid_from
        self.valid_to = valid_to
        self.max_total_uses = max_total_uses
        self.per_customer_limit = per_customer_limit
        self.stackable = stackable
        self.campaign_id = campaign_id