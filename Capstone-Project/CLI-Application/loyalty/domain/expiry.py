def expire_points(entries, today):
    expired_points = 0
    expiry_entries = []

    for entry in entries:
        if (
            entry["expires_at"] < today
            and entry["available_points"] > 0
        ):
            points = entry["available_points"]

            expired_points += points

            expiry_entries.append({
                "source_ref": entry["entry_id"],
                "entry_type": "expire",
                "points": -points,
                "created_at": today
            })

    return {
        "expired_points": expired_points,
        "expiry_entries": expiry_entries
    }