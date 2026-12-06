from datetime import date, timedelta

from loyalty.models.campaign import Campaign
from loyalty.domain.liability import calculate_liability


while True:
    print("\n===== CAMPAIGN LIABILITY =====")
    print("1. Calculate Campaign Liability")
    print("2. Exit")

    choice = input("Enter choice: ")

    if choice == "1":
        try:
            campaign_id = input("Enter campaign ID: ")
            budget = float(input("Enter campaign budget: "))

            campaign = Campaign(
                campaign_id,
                budget,
                date.today(),
                date.today() + timedelta(days=30)
            )

            points = int(input("Enter unredeemed points: "))

            coupon_value = float(
                input("Enter unredeemed coupon value: ")
            )

            result = calculate_liability(
                points,
                coupon_value,
                campaign.budget_inr
            )

            print("\n===== CAMPAIGN REPORT =====")
            print("Campaign ID:", campaign.campaign_id)
            print("Budget: Rs.", result["budget_inr"])
            print("Points Value: Rs.", result["points_value"])
            print("Coupon Value: Rs.", result["coupon_value"])
            print("Total Liability: Rs.", result["liability_inr"])
            print("Budget Used:", result["percent_used"], "%")
            print("Remaining Budget: Rs.", result["remaining_budget"])

        except ValueError as error:
            print("Error:", error)

    elif choice == "2":
        print("Thank you!")
        break

    else:
        print("Invalid choice")