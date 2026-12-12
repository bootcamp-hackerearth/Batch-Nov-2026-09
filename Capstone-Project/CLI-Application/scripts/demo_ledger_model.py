from datetime import date

from loyalty.models.points_ledger import PointsLedger


earn_entry = PointsLedger.create(
    member_id="M001",
    entry_type="earn",
    points=500,
    source_ref="TXN001",
    campaign_id="C001"
)

redeem_entry = PointsLedger.create(
    member_id="M001",
    entry_type="redeem",
    points=-200,
    source_ref="TXN002"
)

print("===== POINTS LEDGER =====")

print("Entry ID:", earn_entry.entry_id)
print("Member ID:", earn_entry.member_id)
print("Earn Record:", earn_entry)
print("Expiry Date:", earn_entry.expires_at)
print("Is Expired:", earn_entry.is_expired(date.today()))

print("\nRedemption Record:", redeem_entry)
print("Expiry Date:", redeem_entry.expires_at)

print(
    "Balance:",
    earn_entry.points + redeem_entry.points
)

try:
    PointsLedger.create(
        member_id="M001",
        entry_type="earn",
        points=-100,
        source_ref="TXN003"
    )

except ValueError as error:
    print("\nError:", error)