from datetime import date, timedelta
from loyalty.models.member import Member
from loyalty.domain.redeem import redeem_fifo

today = date.today()

member_id = input("Enter Member ID: ")

member = Member(
    member_id,
    "sample_mobile_hash",
    "sample_email_hash"
)

entries = [
    {
        "entry_id": "E001",
        "available_points": 300,
        "created_at": today - timedelta(days=2),
        "expires_at": today + timedelta(days=363)
    },
    {
        "entry_id": "E002",
        "available_points": 200,
        "created_at": today - timedelta(days=1),
        "expires_at": today + timedelta(days=364)
    }
]

while True:

    print("\n===== LOYALTY PROGRAMME =====")
    print("1. View Member Details")
    print("2. Check Points Balance")
    print("3. Redeem Points")
    print("4. Exit")

    choice = input("Enter your choice: ")

    if choice == "1":

        print("Member ID:", member.member_id)
        print("Member Tier:", member.tier)

    elif choice == "2":

        balance = sum(
            entry["available_points"]
            for entry in entries
            if entry["expires_at"] >= today
        )

        print("Available Points:", balance)

    elif choice == "3":

        try:
            points = int(input("Enter points to redeem: "))

            result = redeem_fifo(entries, points, today)

            for item in result["consumed"]:
                for entry in entries:

                    if entry["entry_id"] == item["entry_id"]:
                        entry["available_points"] -= item["points"]

            print("Redemption successful")
            print("Redeemed Points:", points)
            print("Discount: Rs.", result["discount"])
            print("Remaining Balance:", result["balance"])

        except ValueError as error:
            print("Error:", error)

    elif choice == "4":

        print("Thank you!")
        break

    else:
        print("Invalid choice")