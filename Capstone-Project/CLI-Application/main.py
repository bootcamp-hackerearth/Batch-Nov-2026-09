from datetime import date, timedelta
from math import isfinite

from loyalty.config import EXPIRY_DAYS
from loyalty.models.member import Member
from loyalty.models.coupon import Coupon

from loyalty.domain.earn import earn_points
from loyalty.domain.redeem import redeem_fifo
from loyalty.domain.tiers import calculate_tier
from loyalty.domain.coupons import (
    check_stacking,
    validate_checkout_coupon
)
from loyalty.jobs.expiry_job import run_expiry_job
from loyalty.domain.liability import (
    calculate_liability,
    check_budget_alert
)


def read_amount(prompt):
    amount = float(input(prompt))
    if not isfinite(amount) or amount < 0:
        raise ValueError("Invalid amount")
    return amount


today = date.today()

members = {}
entries = {}
ledger = []

coupons = {
    "SAVE20": Coupon(
        "SAVE20", "percent_off", 20,
        today, today + timedelta(days=30),
        100, "C001"
    ),

    "FLAT100": Coupon(
        "FLAT100", "fixed_off", 100,
        today, today + timedelta(days=30),
        100, "C001"
    ),

    "BUY2GET1": Coupon(
        "BUY2GET1", "buy_x_get_y", 1,
        today, today + timedelta(days=30),
        100, "C001", stackable=True
    )
}


def get_member():
    member_id = input("Enter Member ID: ").strip()

    if member_id not in members:
        raise ValueError("Member not found")

    return member_id


def get_balance(member_id):
    return sum(
        entry["available_points"]
        for entry in entries[member_id]
        if entry["expires_at"] >= today
    )


while True:

    today = date.today()

    print("\n===== LOYALTY PROGRAMME =====")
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

    choice = input("Enter choice: ")

    try:

       
        if choice == "1":

            mobile = input("Enter mobile number: ").strip()
            email = input("Enter email (optional): ").strip()

            mobile_hash = Member.hash_mobile(mobile)

            if any(
                member.mobile_hash == mobile_hash
                for member in members.values()
            ):
                print("Member already registered")
                continue

            member = Member.register(
                mobile,
                email or None
            )

            member_id = member.member_id

            members[member_id] = member
            entries[member_id] = []

            print("Member registered successfully")
            print("Member ID:", member_id)
            print("Default Tier:", member.tier)

        # Member details
        elif choice == "2":

            member_id = get_member()
            member = members[member_id]

            print("Member ID:", member.member_id)
            print("Tier:", member.tier)
            print("Balance:", get_balance(member_id))

        # Earn points
        elif choice == "3":

            member_id = get_member()

            total = read_amount("Enter grand total after discounts: ")
            tax = read_amount("Enter tax amount: ")

            points = earn_points(total, tax)

            entry = {
                "entry_id": "E" + str(len(ledger) + 1),
                "available_points": points,
                "earned_points": points,
                "created_at": today,
                "expires_at": today + timedelta(days=EXPIRY_DAYS)
            }

            entries[member_id].append(entry)

            ledger.append({
                "member_id": member_id,
                "entry_type": "earn",
                "points": points
            })

            print("Points Earned:", points)
            print("Available Balance:", get_balance(member_id))

        # Check balance
        elif choice == "4":

            member_id = get_member()

            print("Available Points:", get_balance(member_id))

        # Redeem points
        elif choice == "5":

            member_id = get_member()

            points = int(input("Enter points to redeem: "))

            result = redeem_fifo(
                entries[member_id],
                points,
                today
            )

            for item in result["consumed"]:
                for entry in entries[member_id]:
                    if entry["entry_id"] == item["entry_id"]:
                        entry["available_points"] -= item["points"]

            ledger.append({
                "member_id": member_id,
                "entry_type": "redeem",
                "points": -points
            })

            print("Redemption successful")
            print("Discount: Rs.", result["discount"])
            print("Remaining Balance:", result["balance"])

        # Calculate tier
        elif choice == "6":

            member_id = get_member()

            try:
                cutoff = today.replace(year=today.year - 1)
            except ValueError:
                cutoff = today.replace(
                    year=today.year - 1, day=28
                )

            earned = sum(
                entry["earned_points"]
                for entry in entries[member_id]
                if cutoff <= entry["created_at"] <= today
            )

            tier = calculate_tier(earned)

            members[member_id].tier = tier

            print("Points Earned in Last 12 Months:", earned)
            print("Membership Tier:", tier)

        # Coupon validation
        elif choice == "7":

            member_id = get_member()

            print("Available Coupons:", ", ".join(coupons))

            code = input("Enter coupon code: ").strip().upper()

            if code not in coupons:
                print("Invalid coupon code")
                continue

            basket = read_amount("Enter basket amount: ")

            total_uses = int(input("Total previous uses: "))
            member_uses = int(input("Previous uses by member: "))

            if total_uses < 0 or member_uses < 0:
                raise ValueError("Invalid usage count")

            cheapest_price = 0
            free_units = 0

            if code == "BUY2GET1":
                quantity = int(input("Enter total item quantity: "))

                if quantity < 0:
                    raise ValueError("Invalid quantity")

                cheapest_price = read_amount(
                    "Enter cheapest item price: "
                )

                free_units = quantity // 3

            result = validate_checkout_coupon(
                coupons[code],
                code,
                member_id,
                members,
                basket,
                today,
                minimum_basket=500,
                total_uses=total_uses,
                member_uses=member_uses,
                cheapest_unit_price=cheapest_price,
                free_units=free_units
            )

            if result["valid"]:
                discount = min(result["discount_inr"], basket)
                print("Coupon is valid")
                print("Discount: Rs.", discount)
            else:
                print("Invalid coupon:", result["reason"])

        # Stacking rules
        elif choice == "8":

            codes = input(
                "Enter coupon codes separated by comma: "
            )

            selected = []

            for code in codes.upper().split(","):
                code = code.strip()

                if code not in coupons:
                    raise ValueError("Invalid coupon code")

                selected.append(coupons[code])

            count = int(input("Number of points redemptions: "))

            if check_stacking(selected, count):
                print("Stacking allowed")
            else:
                print("Stacking not allowed")

        # Expiry job
        elif choice == "9":

            total_expired = 0

            for member_id in members:

                result = run_expiry_job(
                    entries[member_id],
                    today
                )

                total_expired += result["expired_points"]

                for record in result["expiry_entries"]:
                    ledger.append({
                        **record,
                        "member_id": member_id
                    })

            print("Expiry job completed")
            print("Expired Points:", total_expired)

        # Campaign liability
        elif choice == "10":

            budget = read_amount("Enter campaign budget: ")
            points = int(input("Enter unredeemed campaign points: "))
            coupon_value = read_amount("Enter unused coupon value: ")

            result = calculate_liability(
                points,
                coupon_value,
                budget
            )

            print("Total Liability: Rs.", result["liability_inr"])
            print("Budget Used:", result["percent_used"], "%")

            if check_budget_alert(result["liability_inr"], budget):
                print("ALERT: Budget threshold reached")
            else:
                print("Budget is within threshold")

        # View ledger
        elif choice == "11":

            if not ledger:
                print("No transactions available")

            for record in ledger:
                print(record)

        # Exit
        elif choice == "12":

            print("Thank you!")
            break

        else:
            print("Invalid choice")

    except ValueError as error:
        print("Error:", error)