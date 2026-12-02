from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal, Optional
from uuid import UUID, uuid4


@dataclass
class Member:
    """Loyalty member table model."""
    mobile_hash: str
    email_hash: str
    tier: Literal["Silver", "Gold", "Platinum"] = "Silver"
    member_id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class PointsLedger:
    """Append-only points movements table model."""
    member_id: UUID
    entry_type: Literal["earn", "redeem", "expire"]
    points: int
    source_ref: str
    campaign_id: Optional[UUID] = None
    entry_id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None

    def __post_init__(self) -> None:
        if self.entry_type == "earn" and self.points <= 0:
            raise ValueError("Earn entries must have positive points.")
        if self.entry_type in ("redeem", "expire") and self.points >= 0:
            raise ValueError(f"{self.entry_type} entries must have negative points.")