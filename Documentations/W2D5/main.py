"""Entry point demonstrating the w2d5_pkg package."""

from w2d5_pkg import BankAccount, Circle, Rectangle, Triangle


def main() -> None:
    """Demonstrate BankAccount read-only balance and Shape subclasses."""
    acc = BankAccount("Alice", 200.0)
    acc.deposit(50.0)
    acc.withdraw(75.0)
    print(f"Account owner: {acc.owner}, Balance: ${acc.balance:.2f}")

    try:
        acc.balance = 9999.0  # type: ignore[misc]
    except AttributeError as exc:
        print(f"Confirmed read-only balance: {exc}")

    shapes = [
        Circle(5),
        Rectangle(4, 6),
        Triangle(3, 4, 5),
    ]
    print("\n--- Shapes ---")
    for shape in shapes:
        print(
            f"{shape.__class__.__name__}: "
            f"area={shape.area():.2f}, perimeter={shape.perimeter():.2f}"
        )


if __name__ == "__main__":
    main()
