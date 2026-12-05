from datetime import datetime
from loyalty.config import GOLD_THRESHOLD, PLATINUM_THRESHOLD

def calculate_member_tier(earn_entries, today=None):
    """Calculates which tier a member belongs to.
    Arg: earn_entries: List[PointsLeger]
            today: datetime | None
        Returns: string possible values:'Platinum','Gold','Silver'
    """
    if today==None:
        today=datetime.now()
    total_points = 0
    for entry in earn_entries:
        if entry.entry_type != "earn":
            continue
        if entry.created_at >= today.replace(year=today.year - 1):
            total_points += entry.points
    if total_points >= PLATINUM_THRESHOLD:
        return "Platinum"
    if total_points >= GOLD_THRESHOLD:
        return "Gold"
    return "Silver"
