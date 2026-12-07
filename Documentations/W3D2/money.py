"""Money class with __repr__, __str__, __eq__, __lt__, and sorting."""

from functools import total_ordering


@total_ordering
class Money:
    """Represents a monetary amount in a given currency."""

    def __init__(self, amount: float, currency: str = "USD") -> None:
        self.amount = round(float(amount), 2)
        self.currency = currency.upper()

    def __repr__(self) -> str:
        return f"Money(amount={self.amount!r}, currency={self.currency!r})"

    def __str__(self) -> str:
        return f"{self.currency} {self.amount:,.2f}"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return self.currency == other.currency and self.amount == other.amount

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError(f"Cannot compare {self.currency} with {other.currency}")
        return self.amount < other.amount


if __name__ == "__main__":
    wallet = [
        Money(120.50),
        Money(15.00),
        Money(250.75),
        Money(15.00),
    ]
    print("repr:", repr(wallet[0]))
    print("str: ", str(wallet[0]))
    print("wallet[1] == wallet[3]:", wallet[1] == wallet[3])
    print("Sorted:", [str(m) for m in sorted(wallet)])
