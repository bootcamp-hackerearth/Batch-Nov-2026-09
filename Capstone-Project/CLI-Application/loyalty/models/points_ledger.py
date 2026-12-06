"""Points ledger entry model."""

from datetime import datetime, timedelta, timezone

from loyalty.config import EXPIRY_DAYS


class PointsLedger:

    def __init__(
        self,
        entry_id,
        member_id,
        entry_type,
        points,
        source_ref,
        campaign_id=None,
        created_at=None,
        expires_at=None
    ):
        self.entry_id = entry_id
        self.member_id = member_id
        self.entry_type = entry_type
        self.points = points
        self.source_ref = source_ref
        self.campaign_id = campaign_id

        if created_at is None:
            self.created_at = datetime.now(timezone.utc)
        else:
            self.created_at = created_at

        if self.entry_type == "earn":
            if expires_at is None:
                self.expires_at = (
                    self.created_at
                    + timedelta(days=EXPIRY_DAYS)
                )
            else:
                self.expires_at = expires_at
        else:
            self.expires_at = None