from datetime import datetime
import uuid


class PointsLedger:

    def __init__(
        self,
        entry_id=None,
        member_id=None,
        entry_type=None,
        points=0,
        source_ref=None,
        campaign_id=None,
        created_at=None,
        expires_at=None
    ):
        self.entry_id = entry_id or  uuid.uuid4()
        self.member_id = member_id
        self.entry_type = entry_type
        self.points = points
        self.source_ref = source_ref
        self.campaign_id = campaign_id
        self.created_at = created_at or datetime.now()
        self.expires_at = expires_at



