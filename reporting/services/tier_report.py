from reporting.services.query import execute_report


def get_tier_report():
    rows = execute_report("membership_tier.sql")

    return [
        {
            "tier": row["tier"],
            "member_count": int(row["member_count"]),
            "distribution_pct": float(row["distribution_pct"]),
            "avg_earned_points": float(row["avg_earned_points"]),
            "avg_transactions_per_member": float(row["avg_transactions_per_member"]),
            "total_earned_points": int(row["total_earned_points"]),
            "total_redeemed_points": int(row["total_redeemed_points"]),
            "members_above_avg_earners": int(row["members_above_avg_earners"]),
        }
        for row in rows
    ]


def get_tier_summary(rows):
    distribution = {"Silver": 0, "Gold": 0, "Platinum": 0}
    total_members = 0
    tiers_present = 0

    for row in rows:
        total_members += row["member_count"]
        distribution[row["tier"]] = row["member_count"]
        if row["member_count"] > 0:
            tiers_present += 1

    return {
        "total_members": total_members,
        "tiers_present": tiers_present,
        "distribution": distribution,
    }
