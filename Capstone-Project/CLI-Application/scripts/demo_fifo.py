from datetime import date
from loyalty.domain.redeem import redeem_fifo

entries = [
    {
        "entry_id": "E002",
        "available_points": 200,
        "created_at": date(2026, 12, 2),
        "expires_at": date(2027, 12, 2)
    },
    {
        "entry_id": "E001",
        "available_points": 300,
        "created_at": date(2026, 12, 1),
        "expires_at": date(2027, 12, 1)
    }
]

result = redeem_fifo(entries, 200, date(2026, 12, 3))

print("Redeemed Points:", result["redeemed_points"])
print("Discount:", result["discount"])
print("Remaining Balance:", result["balance"])
print("Consumed Entries:", result["consumed"])