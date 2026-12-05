class ExpiryJob:
    """
    Create expiry entries for earned points
    that have passed their expiry date.
    """

    def __call__(self, earn_entries, today, existing_expire_entries=None):

        if existing_expire_entries is None:
            existing_expire_entries = []

        expire_entries = []

        for entry in earn_entries:

            # Process only earn entries
            if entry.get("entry_type") != "earn":
                continue

            # Skip entries without an expiry date
            if entry.get("expires_at") is None:
                continue

            # Points must have passed their expiry date
            if entry["expires_at"] >= today:
                continue

            # Calculate the unused points
            available_points = (
                entry["points"] - entry.get("used_points", 0)
            )

            # Skip fully redeemed entries
            if available_points <= 0:
                continue

            # Check whether an expiry entry already exists
            already_expired = any(
                expired.get("entry_type") == "expire"
                and expired.get("source_ref") == entry["source_ref"]
                for expired in existing_expire_entries
            )

            if already_expired:
                continue

            # Create a negative expiry entry
            expire_entry = {
                "entry_type": "expire",
                "points": -available_points,
                "source_ref": entry["source_ref"],
                "created_at": today
            }

            expire_entries.append(expire_entry)

        return expire_entries