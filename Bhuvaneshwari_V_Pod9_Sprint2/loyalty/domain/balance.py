from datetime import date, timedelta


class LedgerConsistencyError(Exception):
    """Raised when the ledger contains inconsistent data."""
    pass


def get_remaining_lots(entries, as_of=None):
    """
    Reconstruct remaining earned points using FIFO.
    """

    if as_of is None:
        as_of = date.today()

    lots = []

    # Process transactions chronologically.
    # Earn entries come first if timestamps are identical.
    ordered_entries = sorted(
        entries,
        key=lambda entry: (
            entry.created_at,
            0 if entry.entry_type == "earn" else 1,
            str(entry.entry_id)
        )
    )

    for entry in ordered_entries:

        transaction_date = entry.created_at.date()

        # Ignore transactions after the calculation date
        if transaction_date > as_of:
            continue

        if entry.entry_type == "earn":

            if entry.expires_at is None or entry.points < 0:
                raise LedgerConsistencyError(
                    "Invalid earn entry"
                )

            lots.append({
                "entry_id": entry.entry_id,
                "remaining": entry.points,
                "expires_at": entry.expires_at,
                "campaign_id": entry.campaign_id
            })

        elif entry.entry_type in ("redeem", "reverse"):

            if entry.points > 0:
                raise LedgerConsistencyError(
                    "Positive reversal requires allocation details"
                )

            remaining_to_deduct = -entry.points

            for lot in lots:

                if remaining_to_deduct == 0:
                    break

                # Expired points cannot be consumed
                if lot["expires_at"] < transaction_date:
                    continue

                deduction = min(
                    lot["remaining"],
                    remaining_to_deduct
                )

                lot["remaining"] -= deduction

                remaining_to_deduct -= deduction

            if remaining_to_deduct > 0:
                raise LedgerConsistencyError(
                    "Ledger deductions exceed available points"
                )

        elif entry.entry_type == "expire":

            # Natural expiry is already handled using expires_at.
            # Do not deduct the same expired points twice.
            continue

        else:

            raise LedgerConsistencyError(
                "Unknown ledger entry type"
            )

    return lots


def calculate_balance(entries, as_of=None):

    if as_of is None:
        as_of = date.today()

    lots = get_remaining_lots(entries, as_of)

    return sum(
        lot["remaining"]
        for lot in lots

        if lot["expires_at"] >= as_of
    )


def get_balance_summary(entries, as_of=None):

    """
    Calculate current balance and points
    expiring within the next 30 days.
    """

    if as_of is None:
        as_of = date.today()

    lots = get_remaining_lots(entries, as_of)

    expiry_limit = as_of + timedelta(days=30)

    balance = 0

    expiring_30d = 0

    for lot in lots:

        remaining = lot["remaining"]

        expiry_date = lot["expires_at"]

        # Ignore expired points
        if expiry_date < as_of:
            continue

        # Add remaining valid points
        balance += remaining

        # Identify points expiring within 30 days
        if as_of <= expiry_date <= expiry_limit:

            expiring_30d += remaining

    return {
        "balance": balance,
        "expiring_30d": expiring_30d
    }