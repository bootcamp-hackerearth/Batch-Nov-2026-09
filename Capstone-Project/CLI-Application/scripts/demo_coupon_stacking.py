
from datetime import date, timedelta
from loyalty.models.coupon import Coupon
from loyalty.domain.coupons import (
    check_stacking,
    validate_checkout_coupon
)

today = date.today()
end_date = today + timedelta(days=30)

members = ["M001", "M002"]

coupons = {
    "SAVE20": Coupon(
        "SAVE20", "percent_off", 20,
        today, end_date, 100, "C001"
    ),

    "FLAT100": Coupon(
        "FLAT100", "fixed_off", 100,
        today, end_date, 100, "C001"
    ),

    "BUY2GET1": Coupon(
        "BUY2GET1", "buy_x_get_y", 1,
        today, end_date, 100, "C001",
        stackable=True
    )
}

while True:
    print("\n===== COUPON VALIDATION =====")
    print("1. View Available Coupons")
    print("2. Validate Coupon")
    print("3. Check Coupon Stacking")
    print("4. Exit")

    choice = input("Enter choice: ")

    try:
        if choice == "1":
            for code, coupon in coupons.items():
                print(code, "-", coupon.type)

        elif choice == "2":
            member_id = input("Enter Member ID: ")
            code = input("Enter coupon code: ").strip().upper()

            if code not in coupons:
                print("Invalid coupon code")
                continue

            basket = float(input("Enter basket amount: "))
            total_uses = int(input("Total previous uses: "))
            member_uses = int(input("Previous uses by member: "))

            if total_uses < 0 or member_uses < 0:
                raise ValueError("Invalid usage count")

            cheapest_price = 0
            free_units = 0

            if code == "BUY2GET1":
                quantity = int(input("Enter total item quantity: "))
                cheapest_price = float(
                    input("Enter cheapest item price: ")
                )

                if quantity < 0 or cheapest_price < 0:
                    raise ValueError("Invalid item details")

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
                print("Coupon is valid")
                print("Discount: Rs.", result["discount_inr"])
            else:
                print("Invalid coupon:", result["reason"])

        elif choice == "3":
            codes = input("Enter coupon codes separated by comma: ")
            codes = codes.upper().split(",")
            codes = [code.strip() for code in codes]

            selected = []

            for code in codes:
                if code not in coupons:
                    raise ValueError("Invalid coupon code")

                selected.append(coupons[code])

            points_count = int(
                input("Number of points redemptions: ")
            )

            if check_stacking(selected, points_count):
                print("Stacking allowed")
            else:
                print("Stacking not allowed")

        elif choice == "4":
            print("Thank you!")
            break

        else:
            print("Invalid choice")

    except ValueError as error:
        print("Error:", error)