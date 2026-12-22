from dataclasses import dataclass
from datetime import date
from typing import Iterable, List, Optional


@dataclass
class ExpiryRecord:
    member_id: str
    points: int                    # positive: how many points expire
    source_ref: str                # entry_id of the earn entry being expired
    campaign_id: Optional[str]


@dataclass
class _Lot:
    entry: object                  # the earn entry
    remaining: int                 # points of that lot not yet spent


class ExpiryCalculator:
    """F-07: finds earn entries that passed expires_at with points still unspent."""

    def calculate(self, ledger_entries: Iterable, today: date) -> List[ExpiryRecord]:
        entries = sorted(ledger_entries, key=lambda e: (e.created_at, str(e.entry_id)))
        lots = self._build_lots(entries)
        self._apply_deductions(entries, lots)

        already_expired = {e.source_ref for e in entries if e.entry_type == "expire"}

        records = []
        for lot in lots.values():
            earn_entry = lot.entry
            if earn_entry.expires_at >= today:          # expire only after the expiry date
                continue
            if earn_entry.entry_id in already_expired:  # never expire twice
                continue
            if lot.remaining <= 0:                      # fully redeemed already
                continue
            records.append(ExpiryRecord(earn_entry.member_id, lot.remaining,
                                        earn_entry.entry_id, earn_entry.campaign_id))
        return records

    @staticmethod
    def _build_lots(entries) -> dict:
        """Each earn entry is a separate lot of points."""
        return {e.entry_id: _Lot(e, e.points)
                for e in entries
                if e.entry_type == "earn" and e.points > 0 and e.expires_at is not None}

    @staticmethod
    def _apply_deductions(entries, lots) -> None:
        """Replay redemptions and reversals against the lots, oldest first (FIFO)."""
        lots_by_member = {}
        for lot in lots.values():
            lots_by_member.setdefault(lot.entry.member_id, []).append(lot)
        for member_lots in lots_by_member.values():
            member_lots.sort(key=lambda lot: (lot.entry.created_at, str(lot.entry.entry_id)))

        for ledger_entry in entries:
            if ledger_entry.entry_type not in ("redeem", "reverse") or ledger_entry.points >= 0:
                continue

            transaction_date = ledger_entry.created_at.date()
            remaining_to_deduct = -ledger_entry.points

            for lot in lots_by_member.get(ledger_entry.member_id, []):
                if remaining_to_deduct <= 0:
                    break
                earn_entry = lot.entry
                if earn_entry.created_at > ledger_entry.created_at:   # earned after this deduction
                    continue
                if earn_entry.expires_at < transaction_date:          # lot had already expired
                    continue
                if lot.remaining <= 0:
                    continue
                take = min(lot.remaining, remaining_to_deduct)
                lot.remaining -= take
                remaining_to_deduct -= take