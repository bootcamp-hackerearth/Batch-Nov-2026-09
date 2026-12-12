from datetime import datetime, timezone
from uuid import uuid4
from hashlib import sha256

from loyalty.domain.tiers import default_tier


class Member:

    def __init__(
        self,
        member_id: str,
        mobile_hash: str,
        email_hash: str | None = None,
        tier: str | None = None,
        created_at: datetime | None = None
    ):

        self.member_id = member_id
        self.mobile_hash = mobile_hash
        self.email_hash = email_hash

        self.tier = default_tier() if tier is None else tier

        self.created_at = (
            created_at or datetime.now(timezone.utc)
        )

    @staticmethod
    def hash_mobile(mobile: str) -> str:

        normalized = (
            mobile.strip()
            .replace(" ", "")
            .replace("-", "")
        )

        if normalized.startswith("+91"):
            normalized = normalized[3:]

        if (
            len(normalized) != 10
            or not normalized.isascii()
            or not normalized.isdigit()
        ):
            raise ValueError("Invalid mobile number")

        return sha256(normalized.encode()).hexdigest()

    @classmethod
    def register(
        cls,
        mobile: str,
        email: str | None = None
    ) -> "Member":

        mobile_hash = cls.hash_mobile(mobile)

        email_hash = None

        if email and email.strip():
            email_hash = sha256(
                email.strip().lower().encode()
            ).hexdigest()

        return cls(
            member_id=str(uuid4()),
            mobile_hash=mobile_hash,
            email_hash=email_hash
        )

    def __str__(self) -> str:

        return (
            f"Member ID: {self.member_id}, "
            f"Tier: {self.tier}"
        )

    def __repr__(self) -> str:

        return (
            f"Member(member_id={self.member_id!r}, "
            f"tier={self.tier!r})"
        )