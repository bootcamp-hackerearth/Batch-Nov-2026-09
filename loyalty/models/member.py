from datetime import datetime
import uuid


class LoyaltyMember:

    def __init__(
        self,
        member_id=None,
        mobile_hash=None,
        email_hash=None,
        tier="BRONZE",
        created_at=None
    ):
        self.member_id = member_id or  uuid.uuid4()
        self.mobile_hash = mobile_hash
        self.email_hash = email_hash
        self.tier = tier
        self.created_at = created_at or datetime.now()


        