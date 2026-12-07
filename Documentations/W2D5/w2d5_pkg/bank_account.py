"""BankAccount with a read-only balance property."""


class InsufficientFundsError(ValueError):
    """Raised when a withdrawal exceeds the available balance."""


class BankAccount:
    """Represents a bank account with a read-only balance property."""

    def __init__(self, owner: str, initial_balance: float = 0.0) -> None:
        if initial_balance < 0:
            raise ValueError("Initial balance cannot be negative.")
        self.owner = owner
        self._balance = float(initial_balance)
        self._history: list[str] = []
        if initial_balance > 0:
            self._history.append(f"Initial deposit: +${initial_balance:.2f}")

    @property
    def balance(self) -> float:
        """Read-only current account balance."""
        return self._balance

    def deposit(self, amount: float) -> float:
        """Deposit a positive amount and return the new balance."""
        if amount <= 0:
            raise ValueError("Deposit amount must be positive.")
        self._balance += amount
        self._history.append(f"Deposit: +${amount:.2f} | Balance: ${self._balance:.2f}")
        return self._balance

    def withdraw(self, amount: float) -> float:
        """Withdraw a positive amount if sufficient funds exist."""
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive.")
        if amount > self._balance:
            raise InsufficientFundsError(
                f"Insufficient funds: requested ${amount:.2f}, available ${self._balance:.2f}"
            )
        self._balance -= amount
        self._history.append(f"Withdraw: -${amount:.2f} | Balance: ${self._balance:.2f}")
        return self._balance

    def get_history(self) -> list[str]:
        """Return a copy of the transaction history."""
        return list(self._history)
