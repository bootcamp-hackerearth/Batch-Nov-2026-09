from datetime import date, timedelta
from loyalty.domain.earn import earn_points
from loyalty.domain.coupons import validate_coupon
from loyalty.models.coupon import Coupon


today = date.today()

coupon = Coupon(
    "SAVE20",
    "percent_off",
    20,
    today - timedelta(days=1),
    today + timedelta(days=30),
    100,
    "C001"
)

while True:
    print("\n===== LOYALTY PROGRAMME =====")
    print("1. Earn Points")
    print("2. Validate Coupon")
    print("3. Exit")

    choice = input("Enter your choice: ")

    try:
        if choice == "1":
            total = float(input("Enter grand total after discounts: "))
            tax = float(input("Enter tax amount: "))

            print("Points Earned:", earn_points(total, tax))

        elif choice == "2":
            code = input("Enter coupon code: ").strip().upper()

            if code != coupon.code:
                print("Invalid coupon code")
                continue

            basket = float(input("Enter basket amount: "))
            uses = int(input("Previous uses by member: "))

            if basket < 0 or uses < 0:
                raise ValueError("Invalid input")

            result = validate_coupon(
                coupon,
                basket,
                today,
                member_uses=uses
            )

            if result["valid"]:
                print("Coupon is valid")
                print("Discount: Rs.", result["discount_inr"])
                print("Final Amount: Rs.",
                      basket - result["discount_inr"])
            else:
                print("Invalid coupon:", result["reason"])

        elif choice == "3":
            print("Thank you!")
            break

        else:
            print("Invalid choice")

    except ValueError as error:
        print("Error:", error)