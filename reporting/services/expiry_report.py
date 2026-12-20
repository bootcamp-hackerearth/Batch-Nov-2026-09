from reporting.services.query import execute_report


def _to_iso_date(value):
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def get_expiry_report():
    rows = execute_report("points_expiry.sql")

    return [
        {
            "member_id": row["member_id"],
            "tier": row["tier"],
            "expired_points": int(row["expired_points"]),
            "expiry_transaction_count": int(row["expiry_transaction_count"]),
            "avg_expired_points": float(row["avg_expired_points"]),
            "first_expired_date": _to_iso_date(row["first_expired_date"]),
            "last_expired_date": _to_iso_date(row["last_expired_date"]),
            "scheduled_expiry_lot_count": int(row["scheduled_expiry_lot_count"]),
            "next_scheduled_expiry_date": _to_iso_date(row["next_scheduled_expiry_date"]),
        }
        for row in rows
    ]


def get_expiry_summary(rows):
    total_expired = sum(row["expired_points"] for row in rows)
    total_txns = sum(row["expiry_transaction_count"] for row in rows)
    affected_members = sum(1 for row in rows if row["expiry_transaction_count"] > 0)
    avg_per_txn = round(total_expired / total_txns, 2) if total_txns > 0 else 0.0

    return {
        "total_expired_points": total_expired,
        "total_expiry_transactions": total_txns,
        "members_with_expired_points": affected_members,
        "avg_expired_per_transaction": avg_per_txn,
    }
