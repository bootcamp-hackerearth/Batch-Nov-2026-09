from datetime import date

from loyalty.domain.balance import (
    get_remaining_lots,
    LedgerConsistencyError
)


# Generate a unique expiry reference
def get_expiry_reference(entry_id):

    return f"EXPIRE:{entry_id}"


# Identify points eligible for expiry
def get_expiry_candidates(entries, as_of=None):

    if as_of is None:

        as_of = date.today()

    # Reconstruct remaining points using existing FIFO logic
    lots = get_remaining_lots(
        entries,
        as_of
    )

    # Identify previously recorded expiry entries
    existing_expiries = {

        entry.source_ref: entry

        for entry in entries

        if entry.entry_type == "expire"
    }

    candidates = []

    for lot in lots:

        # Skip fully redeemed lots
        if lot["remaining"] <= 0:

            continue

        # Skip points that are still valid
        if lot["expires_at"] >= as_of:

            continue

        # Unique reference for this earning lot
        source_ref = get_expiry_reference(
            lot["entry_id"]
        )

        # Prevent duplicate expiry
        existing = existing_expiries.get(source_ref)

        if existing is not None:

            # Verify that the previous expiry is consistent
            if existing.points != -lot["remaining"]:

                raise LedgerConsistencyError(
                    "Existing expiry amount is inconsistent"
                )

            continue

        # Prepare an expiry transaction
        candidates.append({

            "earn_entry_id": lot["entry_id"],

            "points": -lot["remaining"],

            "source_ref": source_ref,

            "campaign_id": lot["campaign_id"]
        })

    return candidates