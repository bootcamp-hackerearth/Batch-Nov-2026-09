from datetime import date, timedelta
from loyalty.config import EXPIRY_DAYS
from loyalty.jobs.expiry_job import run_expiry_job


today = date.today()

entries = [
    {
        "entry_id": "E001",
        "available_points": 100,
        "created_at": today - timedelta(days=366),
        "expires_at": today - timedelta(days=1)
    },
    {
        "entry_id": "E002",
        "available_points": 300,
        "created_at": today,
        "expires_at": today + timedelta(days=EXPIRY_DAYS)
    }
]

ledger = []

while True:
    print("\n===== POINTS EXPIRY =====")
    print("1. View Points Entries")
    print("2. Check Available Balance")
    print("3. Run Expiry Job")
    print("4. View Expiry Ledger")
    print("5. Exit")

    choice = input("Enter choice: ")

    if choice == "1":
        for entry in entries:
            print("Entry ID:", entry["entry_id"])
            print("Remaining Points:", entry["available_points"])
            print("Expiry Date:", entry["expires_at"])
            print("--------------------")

    elif choice == "2":
        balance = sum(
            entry["available_points"]
            for entry in entries
            if entry["expires_at"] >= today
        )

        print("Available Balance:", balance)

    elif choice == "3":
        result = run_expiry_job(entries, today)

        ledger.extend(result["expiry_entries"])

        print("Expiry job completed")
        print("Expired Points:", result["expired_points"])

        balance = sum(
            entry["available_points"]
            for entry in entries
            if entry["expires_at"] >= today
        )

        print("Remaining Balance:", balance)

    elif choice == "4":
        if not ledger:
            print("No expiry records")

        for entry in ledger:
            print(entry)

    elif choice == "5":
        print("Thank you!")
        break

    else:
        print("Invalid choice")