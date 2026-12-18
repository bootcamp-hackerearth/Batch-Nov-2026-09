from dataclasses import dataclass
from decimal import Decimal
from typing import Tuple


@dataclass(frozen=True)
class BasketItem:
    sku_id: str
    qty: int
    unit_price: Decimal


@dataclass(frozen=True)
class Basket:
    total: Decimal
    items: Tuple[BasketItem, ...] = ()

    def unit_prices(self):
        """One entry per physical unit: qty 3 at 100 gives [100, 100, 100]."""
        return [i.unit_price for i in self.items for _ in range(i.qty)]