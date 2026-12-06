"""
Shared ledger logic (F-02, F-07, F-08, R-03).

ONE replay of the append-only ledger is used by redeem, expiry, liability
and balance, so they can never disagree about what is still available.

Rules applied everywhere:
  * an earn entry with expires_at = None expires created_at + 365 days (R-03)
  * an entry is expired when expires_at <= now
  * redeem and negative `reverse` entries consume the oldest unexpired
    earn points first (FIFO);  `expire` entries zero one earn entry
  * a positive `reverse` entry is a credit (points given back)
"""
from datetime import datetime, timedelta

from config import EXPIRY_DAYS


def calculate_expiry_date(created_at):
    """R-03 / F-01: expiry = earn date + 365 days."""
    return created_at + timedelta(days=EXPIRY_DAYS)


def effective_expires_at(entry):
    return entry.expires_at or calculate_expiry_date(entry.created_at)


def is_expired(expires_at, now):
    return expires_at <= now


def as_of(ledger, now):
    """Entries that exist at `now` (does not modify the ledger)."""
    return [entry for entry in ledger if entry.created_at <= now]


def _chronological(entries):
    ordered = sorted(enumerate(entries), key=lambda pair: (pair[1].created_at, pair[0]))
    return [entry for _, entry in ordered]


def allocate_ledger(ledger, member_id=None):
    """
    Replay the ledger and return {str(entry_id): bucket} where bucket is
    {"entry", "member_id", "remaining", "expires_at"} for every credit entry.
    """
    entries = [e for e in ledger if member_id is None or e.member_id == member_id]
    buckets = {}

    for entry in entries:
        if entry.entry_type in ("earn", "reverse") and entry.points > 0:
            buckets[str(entry.entry_id)] = {
                "entry": entry,
                "member_id": entry.member_id,
                "remaining": entry.points,
                "expires_at": effective_expires_at(entry),
            }

    debits = [
        e for e in entries 
        if e.entry_type in ("redeem", "reverse", "expire") and e.points < 0
    ]

    # Replay the debits in chronological order, consuming the oldest unexpired earn points first (FIFO).
    for movement in _chronological(debits):#calls debits in tuple of chronological order
        amount = -movement.points

        if movement.entry_type == "expire":
            bucket = buckets.get(str(movement.source_ref))
            if bucket is not None:
                bucket["remaining"] = max(0, bucket["remaining"] - amount)
            continue

        # fiiletring the earn,reverse positive entries thst sre cerated before the debit movemnet so they can be decresed
        eligible = sorted(
            (
                b for b in buckets.values()
                if b["member_id"] == movement.member_id
                and b["remaining"] > 0
                and b["entry"].created_at <= movement.created_at
                and not is_expired(b["expires_at"], movement.created_at)
            ),
            key=lambda b: b["entry"].created_at,
        )
        for bucket in eligible:
            if amount <= 0:
                break
            take = min(bucket["remaining"], amount)
            bucket["remaining"] -= take
            amount -= take

    return buckets


def get_available_points(ledger, member_id, now=None):
    """Spendable balance at `now`: unexpired, unredeemed points (never < 0)."""
    now = now or datetime.now()
    buckets = allocate_ledger(as_of(ledger, now), member_id)
    return sum(
        b["remaining"] for b in buckets.values()
        if not is_expired(b["expires_at"], now)
    )


def get_balance(ledger, member_id, now=None):
    """Alias of get_available_points - the balance a member can use."""
    return get_available_points(ledger, member_id, now)


def get_ledger_balance(ledger, member_id):
    """Plain sum of all ledger movements for the member."""
    return sum(e.points for e in ledger if e.member_id == member_id)


def get_expiring_points(ledger, member_id, now=None, days=30):
    """Points that will expire within `days` (TDD API: expiring_30d)."""
    now = now or datetime.now()
    horizon = now + timedelta(days=days)
    buckets = allocate_ledger(as_of(ledger, now), member_id)
    return sum(
        b["remaining"] for b in buckets.values()
        if now < b["expires_at"] <= horizon
    )