from datetime import date, datetime, timedelta
from loyalty.models import Member, PointsLedger
from loyalty.domain.redeem import redeem_points, Rule2Exception
from loyalty.domain.expiry import calculate_expired_entries
from loyalty.domain.tiers import calculate_member_tier
import json
from pathlib import Path
DATA_FILE = Path(__file__).parent / "data" / "points_ledger.json"
def save_ledger():
    with open(DATA_FILE, "w") as file:
        json.dump([
                [entry.entry_id, entry.member_id, entry.entry_type,
                entry.points, entry.source_ref]
                for entry in points_ledger],file, indent=4)
members = [
    Member("M001", "hash001", "email001"),
    Member("M002", "hash002", "email002")]

points_ledger = [
    PointsLedger("E001", "M001", "earn", 1000, "T001"),
    PointsLedger("E002", "M001", "earn", 500, "T002"),
    PointsLedger("R001", "M001", "redeem", -200, "E001"),
    PointsLedger("E003", "M002", "earn", 800, "T003"),
    PointsLedger("E004", "M002", "earn", 300, "T004",
        created_at=datetime.now() - timedelta(days=366))
]
ledger_count=100
def main():
    global ledger_count
    while True:
        print("\n===== LOYALTY MANAGEMENT SYSTEM =====")
        print("1. View Points Balance")
        print("2. Redeem Points")
        print("3. View Points Ledger")
        print("4. View Membership Tier")
        print("5. Exit")
        choice = input("Enter your choice: ")

        if choice == "1":
            member_id = input("Enter Member ID: ")
            if member_id not in [member.member_id for member in members]:
                print("Member not found.")
                continue

            earn_entries = [ entry for entry in points_ledger
                if entry.member_id == member_id and entry.entry_type == "earn"]
            redemption_entries = [entry for entry in points_ledger
                if entry.member_id == member_id and entry.entry_type == "redeem"
            ]

            expired_entries = calculate_expired_entries(earn_entries, redemption_entries)
            expired_points = sum(abs(entry.points) for entry in expired_entries)
            balance = sum(entry.points for entry in points_ledger
                if entry.member_id == member_id)-expired_points
            print("Available Points:", balance)

        elif choice == "2":
            member_id = input("Enter Member ID: ")
            if member_id not in [member.member_id for member in members]:
                print("Member not found.")
                continue

            earn_entries = [entry for entry in points_ledger
                if entry.member_id == member_id and entry.entry_type == "earn"]
            redemption_entries = [entry for entry in points_ledger
                if entry.member_id == member_id and entry.entry_type == "redeem"]

            try:
                points = int(input("Enter points to redeem: "))
                result = redeem_points(
                    earn_entries, redemption_entries, points, date.today())
                if result["success"]:
                    for allocation in result["allocations"]:
                        points_ledger.append(
                            PointsLedger(f"R{ledger_count:03d}",
                                member_id, "redeem", -allocation["points_used"],
                                allocation["entry_id"]))
                        ledger_count+=1
                    save_ledger()

                    print("Redemption successful!")
                    print("Redeemed Points:", points)
                    print("Remaining Balance:", sum(
                        entry.points for entry in points_ledger
                        if entry.member_id == member_id))
                else:
                    print("Redemption failed:", result["reason"])

            except (ValueError, Rule2Exception) as error:
                print("Error:", error)

        elif choice == "3":
            member_id = input("Enter Member ID: ")

            if member_id not in [member.member_id for member in members]:
                print("Member not found.")
                continue

            print("\n===== POINTS LEDGER =====")
            for entry in points_ledger:
                if entry.member_id == member_id:
                    print("Entry ID:", entry.entry_id)
                    print("Type:", entry.entry_type)
                    print("Points:", entry.points)
                    print("Source:", entry.source_ref)
                    print("-------------------------")

        elif choice=="4":
            member_id = input("Enter Member ID: ")
            if member_id not in [member.member_id for member in members]:
                print("Member not found.")
                continue
            earn_entries = [ entry for entry in points_ledger
                        if entry.member_id == member_id and entry.entry_type == "earn"]
            print(f"Tier: {calculate_member_tier(earn_entries)}")

        elif choice == "5":
            print("Thank you!")
            break

        else:
            print("Invalid choice.")

if __name__ == "__main__":
    save_ledger()
    main()

