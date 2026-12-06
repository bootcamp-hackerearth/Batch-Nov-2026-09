from datetime import datetime, timezone
from loyalty.domain.tiers import default_tier


class Member:

    def __init__(self, member_id, mobile_hash,
                 email_hash, tier=None, created_at=None):

        self.member_id = member_id
        self.mobile_hash = mobile_hash
        self.email_hash = email_hash
        self.tier = default_tier() if tier is None else tier

        self.created_at = (
            created_at or datetime.now(timezone.utc)
        )