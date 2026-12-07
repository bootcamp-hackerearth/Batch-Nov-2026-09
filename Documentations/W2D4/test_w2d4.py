"""Assert-based checks for Book and BankAccount."""

from bank_account import BankAccount, InsufficientFundsError
from book import Book


def test_book() -> None:
    """Verify Book attributes, classmethod, staticmethod, and counter."""
    Book.total_books = 0

    assert Book.is_valid_year(2020) is True
    assert Book.is_valid_year(1400) is False
    assert Book.is_valid_year(9999) is False

    b1 = Book("Dune", "Frank Herbert", 1965)
    b2 = Book.from_string("The Pragmatic Programmer | Hunt & Thomas | 1999")

    assert b1.title == "Dune"
    assert b2.author == "Hunt & Thomas"
    assert b2.year == 1999
    assert Book.total_books == 2

    try:
        Book("Future Book", "Author", 3000)
        assert False, "Expected ValueError for invalid year"
    except ValueError:
        pass


def test_bank_account() -> None:
    """Verify BankAccount deposit, withdraw, history, and insufficient funds error."""
    acc = BankAccount("Bob", 100.0)
    assert acc.balance == 100.0
    assert len(acc.get_history()) == 1

    acc.deposit(50.0)
    assert acc.balance == 150.0

    acc.withdraw(40.0)
    assert acc.balance == 110.0
    assert len(acc.get_history()) == 3

    try:
        acc.withdraw(500.0)
        assert False, "Expected InsufficientFundsError"
    except InsufficientFundsError:
        pass


if __name__ == "__main__":
    test_book()
    test_bank_account()
    print("All W2D4 assert-based checks passed!")
