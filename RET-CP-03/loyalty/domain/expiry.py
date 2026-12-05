from datetime import datetime, date
from loyalty.models import PointsLedger

def calculate_expired_entries(earn_entries, redemption_entries):
    today=date.today()
    expired_entries = []
    # Process earn entries that have expired
    for earn in earn_entries:
        if earn.expires_at is None:
            continue
        if earn.expires_at >= today:
            continue

        # Calculate how many points from this earn entry have already been redeemed
        redeemed_points = 0
        for redemption in redemption_entries:
            if redemption.points >= 0:
                continue

            # Match redemption to its original earn entry
            if redemption.source_ref == earn.entry_id:
                redeemed_points += abs(redemption.points)

        remaining_points = max(0, earn.points - redeemed_points)

        # Create expiry entry only if points remain
        if remaining_points > 0:
            expiry_entry = PointsLedger(entry_id=None, member_id=earn.member_id,
                entry_type="expire",
                points=-remaining_points,
                source_ref=earn.entry_id,
                campaign_id=earn.campaign_id,
                created_at=datetime.now(),
                expires_at=None)
            expired_entries.append(expiry_entry)
    return expired_entries
