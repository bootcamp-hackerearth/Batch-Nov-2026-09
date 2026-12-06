from loyalty.domain.expiry import expire_points


def run_expiry_job(entries, today):
    result = expire_points(entries, today)

    for expired in result["expiry_entries"]:
        for entry in entries:
            if entry["entry_id"] == expired["source_ref"]:
                entry["available_points"] = 0

    return result