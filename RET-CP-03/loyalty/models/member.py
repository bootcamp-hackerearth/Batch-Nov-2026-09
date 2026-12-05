#Task 4 sheet2
from datetime import datetime
class Member:
    def __init__(self, member_id, mobile_hash, email_hash=None, tier="Silver", created_at=None):
        self.member_id = member_id
        self.mobile_hash = mobile_hash
        self.email_hash = email_hash
        self.tier = tier
        self.created_at = created_at or datetime.now()
#Also F3 implementation. Tier silver by default