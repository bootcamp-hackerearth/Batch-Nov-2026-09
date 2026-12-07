
from datetime import date, timedelta
from decimal import Decimal

from loyalty.domain.earn import calculate_earn_points
from loyalty.domain.tiers import calculate_member_tier
from loyalty.domain.coupons import validate_coupon, validate_coupon_stacking
from loyalty.domain.expiry import ExpiryJob
from loyalty.domain.liability import calculate_campaign_liability
from loyalty.domain.models import Campaign


# In-memory storage
members = [
     {
        "member_id": "M001",
        "name": "Biko",
        "mobile": "9876543210",
        "tier": "Silver"
    },
    {
        "member_id": "M002",
        "name": "Niko",
        "mobile": "9876543211",
        "tier": "Silver"
    },
    {
        "member_id": "M003",
        "name": "Ziko",
        "mobile": "9876543212",
        "tier": "Silver"
    }
]
points_ledger = []
coupon_redemptions = []

coupons = [
    {
        "code": "SAVE20",
        "type": "percent_off",
        "value": 20,
        "min_basket": 500,
        "valid_from": date(2026, 12, 1),
        "valid_to": date(2026, 12, 31),
        "max_total_uses": 100,
        "per_customer_limit": 1,
        "stackable": False
    },
    {
        "code": "EXTRA",
        "type": "buy_x_get_y",
        "value": 0,
        "stackable": True
    }
]


# Common helper functions
def find_member(member_id):
    for member in members:
        if member["member_id"] == member_id:
            return member
    return None


def get_member():
    member_id = input("Enter Member ID: ").strip()
    member = find_member(member_id)

    if member is None:
        print("Member not found.")
        return None

    return member


def get_balance(member_id):
    today = date.today()
    balance = 0

    for entry in points_ledger:
        if entry["member_id"] == member_id:
            if entry["entry_type"] == "earn":
                expiry = date.fromisoformat(entry["expires_at"])

                if expiry >= today:
                    balance += entry["points"] - entry["used_points"]

    return balance


# Option 1: Register Member
def register_member():
    print("\n===== REGISTER MEMBER =====")

    name = input("Enter member name: ").strip()
    mobile = input("Enter mobile number: ").strip()

    if not name or not mobile:
        print("Name and mobile number cannot be empty.")
        return

    for member in members:
        if member["mobile"] == mobile:
            print("Mobile number already registered.")
            return

    member_id = "M" + str(len(members) + 1).zfill(3)

    members.append({
        "member_id": member_id,
        "name": name,
        "mobile": mobile,
        "tier": "Silver"
    })

    print("Member registered successfully!")
    print("Member ID:", member_id)


# Option 2: View Member Details
def view_member_details():
    print("\n===== VIEW MEMBER DETAILS =====")

    member = get_member()

    if member is None:
        return

    print("Member ID:", member["member_id"])
    print("Name:", member["name"])
    print("Mobile:", member["mobile"])
    print("Membership Tier:", member["tier"])


# Option 3: Earn Points
def earn_points():
    print("\n===== EARN POINTS =====")

    member = get_member()

    if member is None:
        return

    try:
        total = float(input("Enter purchase amount: "))
        tax = float(input("Enter tax amount: "))

        if total <= 0 or tax < 0 or tax > total:
            print("Please enter valid amounts.")
            return

    except ValueError:
        print("Please enter valid numbers.")
        return

    finally:
     print("Earn points input process completed.")

    points = calculate_earn_points(total, tax)
    today = date.today()

    points_ledger.append({
        "member_id": member["member_id"],
        "entry_type": "earn",
        "points": points,
        "used_points": 0,
        "source_ref": "TXN" + str(len(points_ledger) + 1).zfill(3),
        "campaign_id": "C001",
        "created_at": today.isoformat(),
        "expires_at": (today + timedelta(days=365)).isoformat()
    })

    print("Points earned successfully!")
    print("Points Earned:", points)
    print("Expiry Date:", today + timedelta(days=365))


# Option 4: Check Points Balance
def check_points_balance():
    print("\n===== CHECK POINTS BALANCE =====")

    member = get_member()

    if member is None:
        return

    balance = get_balance(member["member_id"])

    print("Member ID:", member["member_id"])
    print("Available Points:", balance)


# Option 5: Redeem Points
def redeem_points():
    print("\n===== REDEEM POINTS =====")

    member = get_member()

    if member is None:
        return

    member_id = member["member_id"]
    today = date.today()
    balance = get_balance(member_id)

    print("Available Points:", balance)

    try:
        points = int(input("Enter points to redeem: "))
    except ValueError:
        print("Please enter a valid whole number.")
        return

    if points < 50:
        print("Minimum redemption is 50 points.")
        return

    if points % 50 != 0:
        print("Points must be redeemed in multiples of 50.")
        return

    if points > balance:
        print("Insufficient points balance.")
        return

    remaining = points

    # FIFO redemption
    for entry in points_ledger:
        if entry["member_id"] == member_id:
            if entry["entry_type"] == "earn":

                expiry = date.fromisoformat(entry["expires_at"])

                if expiry >= today:
                    unused = entry["points"] - entry["used_points"]
                    used = min(remaining, unused)

                    entry["used_points"] += used
                    remaining -= used

                    if remaining == 0:
                        break

    print("Points redeemed successfully!")
    print("Points Redeemed:", points)
    print("Remaining Balance:", balance - points)


# Option 6: View Membership Tier
def view_membership_tier():
    print("\n===== VIEW MEMBERSHIP TIER =====")

    member = get_member()

    if member is None:
        return

    earn_entries = []

    for entry in points_ledger:
        if entry["member_id"] == member["member_id"]:
            if entry["entry_type"] == "earn":
                copied_entry = entry.copy()
                copied_entry["created_at"] = date.fromisoformat(
                    entry["created_at"]
                )
                earn_entries.append(copied_entry)

    tier = calculate_member_tier(earn_entries, date.today())
    member["tier"] = tier

    print("Member ID:", member["member_id"])
    print("Membership Tier:", tier)


# Option 7: Validate Coupon
def validate_coupon_option():
    print("\n===== VALIDATE COUPON =====")

    code = input("Enter coupon code: ").strip().upper()
    member = get_member()

    if member is None:
        return

    try:
        basket = Decimal(input("Enter basket amount: "))

        if basket <= 0:
            print("Basket amount must be greater than zero.")
            return

    except ValueError:
        print("Please enter a valid amount.")
        return

    selected_coupon = None

    for coupon in coupons:
        if coupon["code"] == code:
            selected_coupon = coupon
            break

    if selected_coupon is None:
        print("Invalid coupon code.")
        return

    total_uses = 0
    member_uses = 0

    for redemption in coupon_redemptions:
        if redemption["code"] == code:
            total_uses += 1

            if redemption["member_id"] == member["member_id"]:
                member_uses += 1

    result = validate_coupon(
        coupon=selected_coupon,
        today=date.today(),
        total_uses=total_uses,
        member_uses=member_uses,
        basket_total=basket,
        entered_code=code,
        member_id=member["member_id"],
        members=[item["member_id"] for item in members]
    )

    if result["valid"]:
        discount = result["discount"]

        print("Coupon is valid!")
        print("Coupon Code:", code)
        print("Discount Amount: Rs.", discount)
        print("Final Amount: Rs.", basket - discount)

    else:
        print("Coupon is invalid.")
        print("Reason:", result["reason"])


# Option 8: Check Coupon Stacking
def check_coupon_stacking():
    print("\n===== CHECK COUPON STACKING =====")

    selected_coupons = []

    try:
        count = int(input("How many coupons do you want to apply? "))

        if count < 1:
            print("Please enter at least one coupon.")
            return

    except ValueError:
        print("Please enter a valid number.")
        return

    for i in range(count):
        code = input("Enter coupon code: ").strip().upper()

        selected_coupon = None

        for coupon in coupons:
            if coupon["code"] == code:
                selected_coupon = coupon
                break

        if selected_coupon is None:
            print("Invalid coupon code:", code)
            return

        selected_coupons.append(selected_coupon)

    try:
        points_count = int(
            input("How many times are points redeemed? ")
        )

        if points_count < 0:
            print("Points redemption count cannot be negative.")
            return

    except ValueError:
        print("Please enter a valid number.")
        return

    result = validate_coupon_stacking(
        selected_coupons,
        points_redemption_count=points_count
    )

    if result["valid"]:
        print("Coupon stacking is allowed!")
    else:
        print("Coupon stacking is not allowed!")

    print(result["reason"])


# Option 9: Run Expiry Job
def run_expiry_job():
    print("\n===== RUN EXPIRY JOB =====")

    today = date.today()
    earn_entries = []

    for entry in points_ledger:
        if entry["entry_type"] == "earn":
            copied_entry = entry.copy()
            copied_entry["expires_at"] = date.fromisoformat(
                entry["expires_at"]
            )
            earn_entries.append(copied_entry)

    existing_expiry_entries = [
        entry for entry in points_ledger
        if entry["entry_type"] == "expire"
    ]

    expiry_job = ExpiryJob()

    new_entries = expiry_job(
        earn_entries,
        today,
        existing_expiry_entries
    )

    total_expired = 0

    for expiry_entry in new_entries:
        for original in points_ledger:
            if original["source_ref"] == expiry_entry["source_ref"]:
                expiry_entry["member_id"] = original["member_id"]
                points_ledger.append(expiry_entry)
                total_expired += abs(expiry_entry["points"])
                break

    print("Expiry job completed!")
    print("Expired Points:", total_expired)


# Option 10: Calculate Campaign Liability
def calculate_liability_option():
    print("\n===== CALCULATE CAMPAIGN LIABILITY =====")

    try:
        budget = Decimal(input("Enter campaign budget: "))

        if budget <= 0:
            print("Budget must be greater than zero.")
            return

    except ValueError:
        print("Please enter a valid budget.")
        return

    today = date.today()

    campaign = Campaign(
        "C001",
        budget,
        80,
        today,
        today + timedelta(days=365)
    )

    earn_entries = []

    for entry in points_ledger:
        if entry["entry_type"] == "earn":
            copied_entry = entry.copy()
            copied_entry["expires_at"] = date.fromisoformat(
                entry["expires_at"]
            )
            earn_entries.append(copied_entry)

    result = calculate_campaign_liability(
        campaign,
        earn_entries,
        [],
        today
    )

    print("\nCampaign ID:", result["campaign_id"])
    print("Unredeemed Points:", result["unredeemed_points"])
    print("Points Liability: Rs.", result["points_liability"])
    print("Coupon Liability: Rs.", result["coupon_liability"])
    print("Total Liability: Rs.", result["total_liability"])
    print("Budget: Rs.", result["budget"])
    print("Budget Used:", result["liability_percentage"], "%")

    if result["budget_alert"]:
        print("ALERT: Campaign budget threshold reached!")
    else:
        print("Campaign budget is within the threshold.")


# Option 11: View Ledger
def view_ledger():
    print("\n===== VIEW POINTS LEDGER =====")

    if not points_ledger:
        print("No transactions available.")
        return

    for entry in points_ledger:
        print("------------------------------")
        print("Member ID:", entry["member_id"])
        print("Transaction Type:", entry["entry_type"])
        print("Points:", entry["points"])

        if "source_ref" in entry:
            print("Source Reference:", entry["source_ref"])

        if "created_at" in entry:
            print("Created At:", entry["created_at"])


# Main Menu
while True:
    print("\n===== LOYALTY MANAGEMENT SYSTEM =====")
    print("1. Register Member")
    print("2. View Member Details")
    print("3. Earn Points")
    print("4. Check Points Balance")
    print("5. Redeem Points")
    print("6. View Membership Tier")
    print("7. Validate Coupon")
    print("8. Check Coupon Stacking")
    print("9. Run Expiry Job")
    print("10. Calculate Campaign Liability")
    print("11. View Ledger")
    print("12. Exit")

    choice = input("\nEnter your choice: ").strip()

    if choice == "1":
        register_member()
    elif choice == "2":
        view_member_details()
    elif choice == "3":
        earn_points()
    elif choice == "4":
        check_points_balance()
    elif choice == "5":
        redeem_points()
    elif choice == "6":
        view_membership_tier()
    elif choice == "7":
        validate_coupon_option()
    elif choice == "8":
        check_coupon_stacking()
    elif choice == "9":
        run_expiry_job()
    elif choice == "10":
        calculate_liability_option()
    elif choice == "11":
        view_ledger()
    elif choice == "12":
        print("Thank you for using the Loyalty Management System!")
        break
    else:
        print("Invalid choice. Please try again.")
