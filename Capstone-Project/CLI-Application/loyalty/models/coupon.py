"""Coupon definition model for RET-CP-03."""

from datetime import date


class Coupon:
    """Represents a promotional coupon."""

    def __init__(
        self,
        code,
        coupon_type,
        value,
        valid_from,
        valid_to,
        max_total_uses,
        campaign_id,
        per_customer_limit=1,
        stackable=False
    ):
        self.code = code
        self.type = coupon_type
        self.value = value
        self.valid_from = valid_from
        self.valid_to = valid_to
        self.max_total_uses = max_total_uses
        self.per_customer_limit = per_customer_limit
        self.stackable = stackable
        self.campaign_id = campaign_id

    def validate_attributes(self) -> None:

        if not self.code.strip():
            raise ValueError("Coupon code is required")

        if self.type not in {
            "percent_off",
            "fixed_off",
            "buy_x_get_y"
        }:
            raise ValueError("Invalid coupon type")

        if self.valid_from > self.valid_to:
            raise ValueError("Invalid validity dates")

        if self.value <= 0:
            raise ValueError("Coupon value must be positive")

        if self.type == "percent_off":
            if not 1 <= self.value <= 50:
                raise ValueError(
                    "Percentage must be between 1 and 50"
                )

        if self.max_total_uses <= 0:
            raise ValueError(
                "Maximum uses must be positive"
            )

        if self.per_customer_limit <= 0:
            raise ValueError(
                "Customer limit must be positive"
            )

    def calculate_discount(
        self,
        basket_total: float,
        items=None
    ) -> float:

        from loyalty.domain.coupons import validate_coupon

        if basket_total < 0:
            raise ValueError("Invalid basket amount")

        result = validate_coupon(
            self,
            basket_total,
            self.valid_from
        )

        if not result["valid"]:
            raise ValueError(result["reason"])

        return float(result["discount_inr"])

    def __str__(self) -> str:
        return f"{self.code} - {self.type}"

    def __repr__(self) -> str:
        return (
            f"Coupon(code={self.code!r}, "
            f"type={self.type!r}, "
            f"value={self.value})"
        )


class PercentageCoupon(Coupon):

    def __init__(
        self,
        code,
        value,
        valid_from,
        valid_to,
        max_total_uses,
        campaign_id,
        per_customer_limit=1,
        stackable=False
    ):

        super().__init__(
            code,
            "percent_off",
            value,
            valid_from,
            valid_to,
            max_total_uses,
            campaign_id,
            per_customer_limit,
            stackable
        )

        self.validate_attributes()


class FixedCoupon(Coupon):

    def __init__(
        self,
        code,
        value,
        valid_from,
        valid_to,
        max_total_uses,
        campaign_id,
        per_customer_limit=1,
        stackable=False
    ):

        super().__init__(
            code,
            "fixed_off",
            value,
            valid_from,
            valid_to,
            max_total_uses,
            campaign_id,
            per_customer_limit,
            stackable
        )

        self.validate_attributes()


class BuyXGetYCoupon(Coupon):

    def __init__(
        self,
        code,
        buy_x,
        get_y,
        valid_from,
        valid_to,
        max_total_uses,
        campaign_id,
        per_customer_limit=1,
        stackable=False
    ):

        if type(buy_x) is not int or buy_x <= 0:
            raise ValueError("Buy quantity must be positive")

        if type(get_y) is not int or get_y <= 0:
            raise ValueError("Free quantity must be positive")

        super().__init__(
            code,
            "buy_x_get_y",
            get_y,
            valid_from,
            valid_to,
            max_total_uses,
            campaign_id,
            per_customer_limit,
            stackable
        )

        self.buy_x = buy_x
        self.get_y = get_y

        self.validate_attributes()

    def calculate_discount(
        self,
        basket_total: float,
        items=None
    ) -> float:

        if basket_total < 0:
            raise ValueError("Invalid basket amount")

        if not items:
            return 0.0

        total_quantity = 0
        prices = []

        for item in items:

            quantity = item["qty"]
            price = item["unit_price"]

            if type(quantity) is not int or quantity < 0:
                raise ValueError("Invalid item quantity")

            if price < 0:
                raise ValueError("Invalid item price")

            if quantity > 0:
                total_quantity += quantity
                prices.append(price)

        if not prices:
            return 0.0

        group_size = self.buy_x + self.get_y

        free_units = (
            total_quantity // group_size
        ) * self.get_y

        cheapest_price = min(prices)

        discount = cheapest_price * free_units

        return min(float(discount), basket_total)