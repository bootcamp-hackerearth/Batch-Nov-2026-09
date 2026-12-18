import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from app.errors import UnprocessableError

CENT = Decimal("0.01")


@dataclass(frozen=True)
class BuyXGetY:
    """Buy X units, get Y free. Parsed from text such as BUY2GET4."""
    buy: int
    get: int

    PATTERN = re.compile(r"^BUY(\d+)GET(\d+)$", re.IGNORECASE)

    @classmethod
    def matches(cls, text) -> bool:
        return bool(text) and cls.PATTERN.match(text.strip()) is not None

    @classmethod
    def from_coupon(cls, coupon) -> "BuyXGetY":
        for text in (coupon.type, coupon.code):          # type first, then code
            if cls.matches(text):
                m = cls.PATTERN.match(text.strip())
                buy, get = int(m.group(1)), int(m.group(2))
                if buy < 1 or get < 1:
                    raise UnprocessableError("BUY and GET must both be at least 1", {"code": coupon.code})
                return cls(buy, get)
        raise UnprocessableError("buy_x_get_y coupon has no BUY<X>GET<Y> definition",
                                 {"code": coupon.code})

    def free_units(self, units: int) -> int:
        return (units // (self.buy + self.get)) * self.get


class DiscountStrategy(ABC):
    @abstractmethod
    def calculate(self, coupon, basket) -> Decimal:
        """Discount in INR for this coupon on this basket."""

    @staticmethod
    def _capped(amount: Decimal, basket) -> Decimal:
        """Never below zero, never above the basket total; rounded half up to 2 places."""
        return min(max(amount, Decimal("0")), basket.total).quantize(CENT, rounding=ROUND_HALF_UP)


class PercentOffDiscount(DiscountStrategy):
    def calculate(self, coupon, basket):
        return self._capped(basket.total * Decimal(str(coupon.value)) / Decimal("100"), basket)


class FixedOffDiscount(DiscountStrategy):
    def calculate(self, coupon, basket):
        return self._capped(Decimal(str(coupon.value)), basket)


class BuyXGetYDiscount(DiscountStrategy):
    def calculate(self, coupon, basket):
        deal = BuyXGetY.from_coupon(coupon)
        prices = basket.unit_prices()
        free = deal.free_units(len(prices))
        amount = min(prices) * free if prices and free else Decimal("0")   # cheapest unit x free units
        return self._capped(amount, basket)


class DiscountStrategyFactory:
    _registry = {
        "percent_off": PercentOffDiscount,
        "fixed_off": FixedOffDiscount,
        "buy_x_get_y": BuyXGetYDiscount,
    }

    @classmethod
    def for_coupon(cls, coupon) -> DiscountStrategy:
        kind = "buy_x_get_y" if BuyXGetY.matches(coupon.type) else coupon.type
        try:
            return cls._registry[kind]()
        except KeyError:
            raise UnprocessableError("unsupported coupon type", {"type": coupon.type})