from loyalty.domain.tiers import calculate_tier
from loyalty.domain.liability import (
    calculate_liability,
    check_budget_alert
)


while True:
    print("\n===== LOYALTY BUSINESS RULES =====")
    print("1. Calculate Membership Tier")
    print("2. Check Campaign Budget Alert")
    print("3. Exit")

    choice = input("Enter choice: ")

    try:
        if choice == "1":
            points = int(input(
                "Enter points earned in last 12 months: "
            ))

            tier = calculate_tier(points)

            print("Membership Tier:", tier)

        elif choice == "2":
            budget = float(input("Enter campaign budget: "))
            points = int(input("Enter unredeemed points: "))
            coupon_value = float(input("Enter unused coupon value: "))

            result = calculate_liability(
                points,
                coupon_value,
                budget
            )

            alert = check_budget_alert(
                result["liability_inr"],
                budget
            )

            print("Total Liability: Rs.", result["liability_inr"])
            print("Budget Used:", result["percent_used"], "%")

            if alert:
                print("ALERT: Campaign budget threshold reached")
            else:
                print("Budget is within threshold")

        elif choice == "3":
            print("Thank you!")
            break

        else:
            print("Invalid choice")

    except ValueError as error:
        print("Error:", error)