
"""Coupon definition model for RET-CP-03."""


class Coupon:
    """Represents a promotional coupon."""

    def __init__(
        self,
        code,
        coupon_type,
        value,
        valid_from,
        valid_to,
        max_total_uses,
        campaign_id,
        per_customer_limit=1,
        stackable=False
    ):
        """Initialise the coupon definition."""

        self.code = code
        self.type = coupon_type
        self.value = value
        self.valid_from = valid_from
        self.valid_to = valid_to
        self.max_total_uses = max_total_uses
        self.per_customer_limit = per_customer_limit
        self.stackable = stackable
        self.campaign_id = campaign_id
