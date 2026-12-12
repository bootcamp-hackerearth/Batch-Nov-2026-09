from datetime import date, timedelta

from loyalty.models.coupon import (
    PercentageCoupon,
    FixedCoupon,
    BuyXGetYCoupon
)


today = date.today()
end_date = today + timedelta(days=30)


percentage_coupon = PercentageCoupon(
    "SAVE20",
    20,
    today,
    end_date,
    100,
    "C001"
)

fixed_coupon = FixedCoupon(
    "FLAT100",
    100,
    today,
    end_date,
    100,
    "C001"
)

buy_coupon = BuyXGetYCoupon(
    "BUY2GET1",
    2,
    1,
    today,
    end_date,
    100,
    "C001",
    stackable=True
)


items = [
    {
        "sku_id": "P001",
        "qty": 2,
        "unit_price": 350
    },
    {
        "sku_id": "P002",
        "qty": 1,
        "unit_price": 300
    }
]


coupons = [
    percentage_coupon,
    fixed_coupon,
    buy_coupon
]


print("===== COUPON OOP DEMONSTRATION =====")
print("Basket Total: Rs. 1000")

for coupon in coupons:

    print("\nCoupon:", coupon)

    discount = coupon.calculate_discount(
        1000,
        items
    )

    print("Discount: Rs.", discount)
    print("Final Amount: Rs.", 1000 - discount)


try:
    invalid_coupon = PercentageCoupon(
        "SAVE60",
        60,
        today,
        end_date,
        100,
        "C001"
    )

except ValueError as error:
    print("\nValidation Error:", error)