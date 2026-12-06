from datetime import date, timedelta
from loyalty.models.coupon import Coupon
from loyalty.domain.coupons import validate_coupon

today = date.today()

while True:
    print("\n===== COUPON TYPES =====")
    print("1. Percentage Discount")
    print("2. Fixed Discount")
    print("3. Buy X Get Y Free")
    print("4. Exit")

    choice = input("Enter choice: ")

    try:
        if choice == "4":
            print("Thank you!")
            break

        if choice not in ["1", "2", "3"]:
            print("Invalid choice")
            continue

        basket = float(input("Enter basket amount: "))

        if basket < 0:
            raise ValueError("Invalid basket amount")

        cheapest_price = 0
        free_units = 0

        if choice == "1":
            coupon_type = "percent_off"
            value = float(input("Enter percentage: "))

        elif choice == "2":
            coupon_type = "fixed_off"
            value = float(input("Enter discount amount: "))

            if value <= 0:
                raise ValueError("Invalid discount amount")

        else:
            coupon_type = "buy_x_get_y"

            x = int(input("Enter X (paid units): "))
            y = int(input("Enter Y (free units): "))
            quantity = int(input("Enter total quantity: "))
            cheapest_price = float(input("Enter cheapest item price: "))

            if x <= 0 or y <= 0 or quantity < 0 or cheapest_price < 0:
                raise ValueError("Invalid offer details")

            free_units = (quantity // (x + y)) * y
            value = y

        coupon = Coupon(
            "OFFER",
            coupon_type,
            value,
            today,
            today + timedelta(days=30),
            100,
            "C001"
        )

        result = validate_coupon(
            coupon,
            basket,
            today,
            cheapest_unit_price=cheapest_price,
            free_units=free_units
        )

        if result["valid"]:
            discount = min(result["discount_inr"], basket)

            print("Coupon is valid")
            print("Discount: Rs.", discount)
            print("Final Amount: Rs.", basket - discount)

        else:
            print("Invalid coupon:", result["reason"])

    except ValueError as error:
        print("Error:", error)