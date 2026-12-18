
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable, Optional


@dataclass
class PointsBucket:
    """One credit entry (earn/reverse) and how many of its points are still unspent."""
    entry_id: str
    created_at: datetime
    remaining: int
    expires_at: Optional[date]
    campaign_id: Optional[str] = None  # NEW: campaign associated with these points

    def is_expired(self, on: datetime) -> bool:
        return self.expires_at is not None and self.expires_at < on.date()

    def is_usable_at(self, moment: datetime) -> bool:
        return (self.remaining > 0
                and self.created_at <= moment
                and not self.is_expired(moment))

    def consume(self, amount: int) -> int:
        """Take up to `amount` points from this bucket and return how many were taken."""
        taken = min(self.remaining, amount)
        self.remaining -= taken
        return taken

    def expire(self, amount: int) -> None:
        self.remaining = max(0, self.remaining - amount)


class LedgerReplay:
    """Replays a member's append-only ledger to derive buckets and balances (F-02, R-03)."""

    CREDIT_TYPES = ("earn", "reverse")
    DEBIT_TYPES = ("redeem", "reverse", "expire")

    def __init__(self, entries: Iterable):
        self._buckets = {}
        self._replay(list(entries))

    # ----- construction (private) -----
    def _replay(self, entries):
        for e in entries:
            if e.entry_type in self.CREDIT_TYPES and e.points > 0:
                self._buckets[e.entry_id] = PointsBucket(
                    e.entry_id,
                    e.created_at,
                    e.points,
                    e.expires_at,
                    e.campaign_id  # NEW: pass campaign_id
                )

        debits = [e for e in entries
                  if e.entry_type in self.DEBIT_TYPES and e.points < 0]

        for debit in sorted(debits, key=lambda e: e.created_at):
            self._apply_debit(debit)

    def _apply_debit(self, debit):
        amount = -debit.points

        if debit.entry_type == "expire":
            # an expire entry's source_ref is the entry_id of the earn row it expires
            bucket = self._buckets.get(debit.source_ref)
            if bucket is not None:
                bucket.expire(amount)
            return

        usable = sorted(
            (b for b in self._buckets.values()
             if b.is_usable_at(debit.created_at)),
            key=lambda b: b.created_at
        )  # oldest first = FIFO

        for bucket in usable:
            if amount <= 0:
                break
            amount -= bucket.consume(amount)

    # ----- public queries -----
    def available(self, now: datetime) -> int:
        """Spendable balance: unexpired, unconsumed points. Never below zero."""
        return sum(
            b.remaining for b in self._buckets.values()
            if not b.is_expired(now)
        )

    def expiring(self, now: datetime, days: int = 30) -> int:
        today = now.date()
        limit = today + timedelta(days=days)

        return sum(
            b.remaining for b in self._buckets.values()
            if b.expires_at is not None
            and today <= b.expires_at <= limit
        )

    # NEW: campaign-specific available balance
    def available_for_campaign(self, campaign_id: str, now: datetime) -> int:
        """Unexpired, unredeemed points that were earned under one campaign."""
        return sum(
            b.remaining for b in self._buckets.values()
            if b.campaign_id == campaign_id
            and not b.is_expired(now)
        )


    def expired_unspent(self, now: datetime):
        """Earn buckets whose expiry date has passed and still hold points (F-07)."""
        return [b for b in self._buckets.values()
                if b.expires_at is not None and b.is_expired(now) and b.remaining > 0]