"""Custom exceptions: InsufficientFundsError and InvalidAmountError."""


class InvalidAmountError(ValueError):
    """Raised when a transaction amount is zero or negative."""


class InsufficientFundsError(Exception):
    """Raised when a withdrawal exceeds the available account balance."""

    def __init__(self, requested: float, available: float) -> None:
        self.requested = requested
        self.available = available
        super().__init__(
            f"Insufficient funds: requested ${requested:.2f}, available ${available:.2f}"
        )


class BankAccount:
    """Typed bank account raising custom exceptions on invalid operations."""

    def __init__(self, owner: str, initial_balance: float = 0.0) -> None:
        if initial_balance < 0:
            raise InvalidAmountError("Initial balance cannot be negative.")
        self.owner: str = owner
        self._balance: float = float(initial_balance)

    @property
    def balance(self) -> float:
        return self._balance

    def deposit(self, amount: float) -> float:
        if amount <= 0:
            raise InvalidAmountError(f"Deposit amount must be positive, got {amount}.")
        self._balance += amount
        return self._balance

    def withdraw(self, amount: float) -> float:
        if amount <= 0:
            raise InvalidAmountError(f"Withdrawal amount must be positive, got {amount}.")
        if amount > self._balance:
            raise InsufficientFundsError(amount, self._balance)
        self._balance -= amount
        return self._balance


if __name__ == "__main__":
    acc = BankAccount("Alice", 100.0)
    try:
        acc.deposit(-10.0)
    except InvalidAmountError as exc:
        print("Caught InvalidAmountError:", exc)

    try:
        acc.withdraw(250.0)
    except InsufficientFundsError as exc:
        print("Caught InsufficientFundsError:", exc)
