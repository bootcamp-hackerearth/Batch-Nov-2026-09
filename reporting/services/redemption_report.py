from reporting.services.query import execute_report


def get_redemption_report():
    rows = execute_report("points_activity.sql")

    return [
        {
            "member_id": row["member_id"],
            "tier": row["tier"],
            "total_redeemed_points": int(row["total_redeemed_points"]),
            "redemption_transaction_count": int(
                row["redemption_transaction_count"]
            ),
            "redemption_inr_value": float(row["redemption_inr_value"]),
        }
        for row in rows
    ]