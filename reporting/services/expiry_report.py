from datetime import date, timedelta

from reporting.services.query import execute_report


def get_expiry_report():
    today = date.today()
    cutoff = today + timedelta(days=30)

    rows = execute_report(
        "points_expiry.sql",
        {
            "today": today,
            "cutoff": cutoff
        }
    )

    return [
        {
            "member_id": row["member_id"],
            "tier": row["tier"],
            "total_expired_points": int(row["total_expired_points"]),
            "remaining_points_approaching_expiry": int(
                row["remaining_points_approaching_expiry"]
            ),
            "points_expiring_next_30_days": int(
                row["points_expiring_next_30_days"]
            ),
            "earliest_upcoming_expiry_date": (
                str(row["earliest_upcoming_expiry_date"])
                if row["earliest_upcoming_expiry_date"] is not None
                else None
            )
        }
        for row in rows
    ]