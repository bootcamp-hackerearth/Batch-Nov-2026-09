from reporting.services.query import execute_report


def get_earn_report():

    rows = execute_report("points_activity.sql")

    return [
        {
            "member_id": row["member_id"],
            "tier": row["tier"],
            "total_earned": int(row["total_earned"]),
            "earning_transactions": int(row["earning_transactions"])
        }
        for row in rows
    ]