from datetime import date
import uuid
from sqlalchemy import select
from loyalty.extensions import db
from loyalty.models.points_ledger import PointsLedger

def expire_points(today=None):
    """Expire remaining points from earn entries whose expires_at
    date is earlier than today.
    Reconstructs remaining earn lots after redemptions and reversals,
    then records expiry ledger entries for the remaining points.
    Returns:
        {
            "members": {
                "member_id_1": expired_points,
                "member_id_2": expired_points
            }
        }
    """
    if today is None:
        today = date.today()

    # Fetch all ledger entries in chronological order.
    ledger_entries = db.session.scalars(
        select(PointsLedger).order_by(
            PointsLedger.created_at.asc(),
            PointsLedger.entry_id.asc()
        )
    ).all()

    if not ledger_entries:
        return {"members": {}}

    earn_entries = [entry for entry in ledger_entries
        if entry.entry_type == "earn" and entry.points > 0
        and entry.expires_at is not None
    ]

    if not earn_entries:
        return {"members": {}}

    # Each earn entry represents a separate points lot.
    lots = {}

    for entry in earn_entries:
        lots[entry.entry_id] = {"entry": entry,"remaining": entry.points}

    # Reconstruct balances after redemptions and reversals.
    for ledger_entry in ledger_entries:

        if ledger_entry.entry_type not in ("redeem", "reverse"):
            continue
        if ledger_entry.points >= 0:
            continue

        transaction_date = ledger_entry.created_at.date()
        remaining_to_deduct = abs(ledger_entry.points)

        # Deduct from eligible lots belonging to this member,
        # oldest first, using FIFO.
        member_lots = sorted(
            (
                lot for lot in lots.values()
                if lot["entry"].member_id == ledger_entry.member_id
            ),
            key=lambda lot: (lot["entry"].created_at,
                str(lot["entry"].entry_id)
            )
        )

        for lot in member_lots:

            if remaining_to_deduct <= 0:
                break

            earn_entry = lot["entry"]

            # Earn entries must exist before the deduction.
            if earn_entry.created_at > ledger_entry.created_at:
                continue

            # Do not consume lots that had expired before
            # the redemption or reversal transaction.
            if earn_entry.expires_at < transaction_date:
                continue

            available = lot["remaining"]
            if available <= 0:
                continue

            points_to_deduct = min(available, remaining_to_deduct)

            lot["remaining"] -= points_to_deduct
            remaining_to_deduct -= points_to_deduct

    # Identify earn entries that already have expiry records.
    already_expired = {
        entry.source_ref
        for entry in ledger_entries
        if entry.entry_type == "expire"
    }

    member_expired = {}

    for lot in lots.values():

        earn_entry = lot["entry"]

        # Expire only after the expiry date.
        if earn_entry.expires_at >= today:
            continue

        # Prevent duplicate expiry records.
        if earn_entry.entry_id in already_expired:
            continue

        remaining_points = lot["remaining"]

        if remaining_points <= 0:
            continue

        expiry_entry = PointsLedger(
            entry_id=str(uuid.uuid4()),
            member_id=earn_entry.member_id,
            entry_type="expire",
            points=-remaining_points,
            source_ref=earn_entry.entry_id,
            campaign_id=earn_entry.campaign_id
        )

        db.session.add(expiry_entry)

        member_expired[earn_entry.member_id] = (
            member_expired.get(earn_entry.member_id, 0)
            + remaining_points
        )

    db.session.commit()

    return {"members": member_expired}
