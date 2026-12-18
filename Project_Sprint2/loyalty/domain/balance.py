from datetime import date

def reconstruct_points_lots(ledger_entries, calculation_date=None):
    """Used to reconstruct remaining points in earning lots using FIFO."""

    if calculation_date is None:
        calculation_date = date.today()

    lots = []

    # Sort ledger entries chronologically.
    # Process earn entries first when timestamps are identical.
    ordered_entries = sorted(
        ledger_entries,
        key=lambda entry: (
            entry.created_at,
            0 if entry.entry_type == "earn" else 1,
            str(entry.entry_id)
        )
    )

    for entry in ordered_entries:

        transaction_date = entry.created_at.date()

        # Ignore transactions after the calculation date.
        if transaction_date > calculation_date:
            continue

        if entry.entry_type == "earn":

            if entry.expires_at is None or entry.points <= 0:
                continue

            lots.append({
                "entry_id": entry.entry_id,
                "remaining": entry.points,
                "expires_at": entry.expires_at,
                "campaign_id": entry.campaign_id
            })

        elif entry.entry_type in ("redeem", "reverse"):

            # Ignore positive and zero deductions.
            if entry.points >= 0:
                continue

            remaining_to_deduct = abs(entry.points)

            for lot in lots:

                if remaining_to_deduct == 0:
                    break

                # Do not consume points earned after this transaction.
                # Do not consume points that had already expired.
                if lot["expires_at"] < transaction_date:
                    continue

                deduction = min(
                    lot["remaining"],
                    remaining_to_deduct
                )

                lot["remaining"] -= deduction
                remaining_to_deduct -= deduction

                # Any excess deduction is ignored.

        elif entry.entry_type == "expire":

            # Expiry is handled using the earning lot's expires_at.
            # Avoid deducting the same points twice.
            continue

    return lots


def calculate_member_balance(ledger_entries, on_date=None):
    """Used to calculate a member's available balance."""

    if on_date is None:
        on_date = date.today()
    lots = reconstruct_points_lots(ledger_entries,on_date)

    return sum(lot["remaining"] for lot in lots
               if lot["expires_at"] >= on_date)
