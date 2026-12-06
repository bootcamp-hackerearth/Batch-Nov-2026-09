
from loyalty.models import Member, PointsLedger

# Create a loyalty member
member = Member(
    member_id="M001",
    mobile_hash="sample_mobile_hash",
    email_hash="sample_email_hash"
)

print("===== LOYALTY MEMBER =====")
print("Member ID:", member.member_id)
print("Membership Tier:", member.tier)
print("Created At:", member.created_at)

# Create an earn entry
earn_entry = PointsLedger(
    entry_id="E001",
    member_id=member.member_id,
    entry_type="earn",
    points=500,
    source_ref="TXN001"
)

# Create a redemption entry
redeem_entry = PointsLedger(
    entry_id="E002",
    member_id=member.member_id,
    entry_type="redeem",
    points=-200,
    source_ref="TXN002"
)

ledger = [earn_entry, redeem_entry]

print("\n===== POINTS LEDGER =====")

balance = 0

for entry in ledger:
    print(f"Entry ID: {entry.entry_id}")
    print(f"Member ID: {entry.member_id}")
    print(f"Entry Type: {entry.entry_type}")
    print(f"Points: {entry.points}")
    print(f"Expires At: {entry.expires_at}")
    print("-" * 35)

    balance += entry.points

print(f"Available Points Balance: {balance}")
