"""Points ledger entry model."""

from datetime import datetime, timedelta, timezone, date
from uuid import uuid4

from loyalty.exceptions import InvalidLedgerEntryError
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

    @classmethod
    def create(
        cls,
        member_id: str,
        entry_type: str,
        points: int,
        source_ref: str,
        campaign_id: str | None = None,
        created_at: datetime | None = None
    ) -> "PointsLedger":

        valid_types = {
            "earn", "redeem", "expire", "reverse"
        }

        if entry_type not in valid_types:
            raise InvalidLedgerEntryError(
                "Invalid ledger entry type"
            )

        if type(points) is not int:
            raise InvalidLedgerEntryError(
                "Points must be an integer"
            )

        if entry_type == "earn" and points <= 0:
            raise InvalidLedgerEntryError(
                "Earn points must be positive"
            )

        if entry_type in {"redeem", "expire"} and points >= 0:
            raise InvalidLedgerEntryError(
                "Redeem and expire points must be negative"
            )

        if entry_type == "reverse" and points == 0:
            raise InvalidLedgerEntryError(
                "Reverse points cannot be zero"
            )

        entry = cls(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type=entry_type,
            points=points,
            source_ref=source_ref,
            campaign_id=campaign_id,
            created_at=created_at
        )

        if isinstance(entry.expires_at, datetime):
            entry.expires_at = entry.expires_at.date()

        return entry

    def is_expired(self, today: date) -> bool:

        if self.expires_at is None:
            return False

        expiry = self.expires_at

        if isinstance(expiry, datetime):
            expiry = expiry.date()

        return expiry < today

    def __str__(self) -> str:

        return (
            f"{self.entry_type.upper()}: "
            f"{self.points} points"
        )

    def __repr__(self) -> str:

        return (
            f"PointsLedger(entry_id={self.entry_id!r}, "
            f"entry_type={self.entry_type!r}, "
            f"points={self.points})"
        )