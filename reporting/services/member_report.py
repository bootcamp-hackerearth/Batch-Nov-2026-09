from reporting.services.query import execute_report


def get_member_activity():
    rows = execute_report("member_activity.sql")

    return [
        {
            "member_id": row["member_id"],
            "tier": row["tier"],
            "transaction_count": int(row["transaction_count"])
        }
        for row in rows
    ]
