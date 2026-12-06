
from decimal import Decimal


# Parent class
class BaseCoupon:
    def __init__(self, coupon):
        self.coupon = coupon

    def calculate_discount(
        self,
        basket_total,
        cheapest_unit_price,
        free_units=None,
        quantity=0
    ):
        raise NotImplementedError


# Child class 1
class PercentOffCoupon(BaseCoupon):
    def calculate_discount(
        self,
        basket_total,
        cheapest_unit_price,
        free_units=None,
        quantity=0
    ):
        value = Decimal(str(self.coupon["value"]))

        if not Decimal("1") <= value <= Decimal("50"):
            return None, "percentage value must be between 1 and 50"

        discount = (
            basket_total * value / Decimal("100")
        ).quantize(Decimal("0.01"))

        return discount, None


# Child class 2
class FixedOffCoupon(BaseCoupon):
    def calculate_discount(
        self,
        basket_total,
        cheapest_unit_price,
        free_units=None,
        quantity=0
    ):
        value = Decimal(str(self.coupon["value"]))

        if value <= 0:
            return None, "fixed discount must be greater than zero"

        return min(value, basket_total), None


# Child class 3
class BuyXGetYCoupon(BaseCoupon):
    def calculate_discount(
        self,
        basket_total,
        cheapest_unit_price,
        free_units=None,
        quantity=0
    ):
        buy_x = self.coupon.get("buy_x")
        get_y = self.coupon.get("get_y")

        if buy_x is None or get_y is None:
            if (
                not isinstance(free_units, int)
                or isinstance(free_units, bool)
                or free_units < 0
            ):
                return None, "buy_x and get_y are required"

            calculated_free_units = free_units

        else:
            if (
                not isinstance(buy_x, int)
                or isinstance(buy_x, bool)
                or not isinstance(get_y, int)
                or isinstance(get_y, bool)
                or buy_x <= 0
                or get_y <= 0
            ):
                return None, "buy_x and get_y must be positive integers"

            if (
                not isinstance(quantity, int)
                or isinstance(quantity, bool)
                or quantity < 0
            ):
                return None, "quantity must be a non-negative integer"

            calculated_free_units = (quantity // buy_x) * get_y

        discount = cheapest_unit_price * calculated_free_units
        return min(discount, basket_total), None


def validate_coupon(
    coupon,
    today,
    total_uses,
    member_uses,
    basket_total,
    stacking_violation=False,
    cheapest_unit_price=Decimal("0"),
    free_units=None,
    quantity=0,
    entered_code=None,
    member_id=None,
    members=None
):
    """
    Validate a coupon and calculate its discount.
    """

    basket_total = Decimal(str(basket_total))
    cheapest_unit_price = Decimal(str(cheapest_unit_price))

    # Check coupon code
    if entered_code is not None and entered_code != coupon["code"]:
        return {"valid": False, "reason": "invalid coupon code"}

    # Check member existence when member records are supplied
    if members is not None:
        existing_member_ids = [
            member.member_id if hasattr(member, "member_id") else member
            for member in members
        ]

        if member_id not in existing_member_ids:
            return {"valid": False, "reason": "unknown member"}

    # Check minimum basket amount, if configured
    minimum_basket = Decimal(str(coupon.get("min_basket", 0)))

    if basket_total < minimum_basket:
        return {
            "valid": False,
            "reason": "minimum basket amount not reached"
        }

    # Check coupon validity dates
    if today < coupon["valid_from"] or today > coupon["valid_to"]:
        return {"valid": False, "reason": "expired"}

    # Check total usage limit
    if total_uses >= coupon["max_total_uses"]:
        return {"valid": False, "reason": "exhausted"}

    # Check member usage limit
    if member_uses >= coupon["per_customer_limit"]:
        return {"valid": False, "reason": "limit reached"}

    # Check stacking rule
    if stacking_violation:
        return {"valid": False, "reason": "stacking not allowed"}

    # Select the correct coupon class
    coupon_type = coupon["type"]

    if coupon_type == "percent_off":
        coupon_object = PercentOffCoupon(coupon)

    elif coupon_type == "fixed_off":
        coupon_object = FixedOffCoupon(coupon)

    elif coupon_type == "buy_x_get_y":
        coupon_object = BuyXGetYCoupon(coupon)

    else:
        return {"valid": False, "reason": "invalid coupon type"}

    # Calculate discount using the overridden method
    discount, error = coupon_object.calculate_discount(
        basket_total,
        cheapest_unit_price,
        free_units,
        quantity
    )

    if error is not None:
        return {"valid": False, "reason": error}

    return {
        "valid": True,
        "discount": discount
    }


def validate_coupon_stacking(coupons, points_redemption_count=0):
    """
    Check coupon stacking rules for one transaction.
    """

    if points_redemption_count > 1:
        return {
            "valid": False,
            "reason": "Only one points redemption is allowed"
        }

    main_coupon_count = 0

    for coupon in coupons:
        coupon_type = coupon["type"]

        if coupon_type in ("percent_off", "fixed_off"):
            main_coupon_count += 1

            if main_coupon_count > 1:
                return {
                    "valid": False,
                    "reason": (
                        "Only one percent_off or fixed_off coupon is allowed"
                    )
                }

        elif coupon.get("stackable") is not True:
            return {
                "valid": False,
                "reason": "Additional coupons must be stackable"
            }

    return {
        "valid": True,
        "reason": "Coupon stacking allowed"
    }
