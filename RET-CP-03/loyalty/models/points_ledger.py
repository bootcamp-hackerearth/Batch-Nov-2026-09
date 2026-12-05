#Task 4 sheet2
from datetime import datetime, timedelta
class PointsLedger:
    def __init__(self, entry_id, member_id, entry_type, points,
                 source_ref, campaign_id=None, created_at=None,
                 expires_at=None):
        self.entry_id = entry_id
        self.member_id = member_id
        self.entry_type = entry_type
        self.points = points
        self.source_ref = source_ref
        self.campaign_id = campaign_id
        self.created_at = created_at or datetime.now()
        if self.entry_type == "earn":          #R-03 implementation
            self.expires_at = (
            self.created_at + timedelta(days=365)).date()
        else:
            self.expires_at = expires_at
