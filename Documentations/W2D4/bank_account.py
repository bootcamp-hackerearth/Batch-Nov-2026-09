"""BankAccount class with deposit, withdraw, transaction history, and error handling."""


class InsufficientFundsError(ValueError):
    """Raised when a withdrawal exceeds the available balance."""


class BankAccount:
    """Represents a bank account with balance and transaction history."""

    def __init__(self, owner: str, initial_balance: float = 0.0) -> None:
        if initial_balance < 0:
            raise ValueError("Initial balance cannot be negative.")
        self.owner = owner
        self.balance = float(initial_balance)
        self.history: list[str] = []
        if initial_balance > 0:
            self.history.append(f"Initial deposit: +${initial_balance:.2f}")

    def deposit(self, amount: float) -> float:
        """Deposit a positive amount and return the new balance."""
        if amount <= 0:
            raise ValueError("Deposit amount must be positive.")
        self.balance += amount
        self.history.append(f"Deposit: +${amount:.2f} | Balance: ${self.balance:.2f}")
        return self.balance

    def withdraw(self, amount: float) -> float:
        """Withdraw a positive amount if sufficient funds exist."""
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive.")
        if amount > self.balance:
            raise InsufficientFundsError(
                f"Insufficient funds: requested ${amount:.2f}, available ${self.balance:.2f}"
            )
        self.balance -= amount
        self.history.append(f"Withdraw: -${amount:.2f} | Balance: ${self.balance:.2f}")
        return self.balance

    def get_history(self) -> list[str]:
        """Return a copy of the transaction history."""
        return list(self.history)


if __name__ == "__main__":
    acc = BankAccount("Alice", 100.0)
    acc.deposit(50.0)
    acc.withdraw(30.0)
    print(f"Owner: {acc.owner}, Balance: ${acc.balance:.2f}")
    for entry in acc.get_history():
        print(" ", entry)
