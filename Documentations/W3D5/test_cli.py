"""Pytest suite for W3D5: fixtures, parametrized tests, and pytest.raises."""

import pytest
from app import BankAccount, InsufficientFundsError, InvalidAmountError, calculate


@pytest.fixture
def funded_account() -> BankAccount:
    """Provide a BankAccount pre-funded with $100.00."""
    return BankAccount("Alice", 100.0)


@pytest.mark.parametrize(
    "a, op, b, expected",
    [
        (2, "+", 3, 5),
        (10, "-", 4, 6),
        (3, "*", 7, 21),
        (15, "/", 3, 5.0),
    ],
)
def test_calculate_operations(a: float, op: str, b: float, expected: float) -> None:
    """Verify arithmetic operations with parametrized inputs."""
    assert calculate(a, op, b) == expected


def test_calculate_divide_by_zero() -> None:
    """Verify ZeroDivisionError is raised on division by zero."""
    with pytest.raises(ZeroDivisionError):
        calculate(10, "/", 0)


def test_deposit_and_withdraw(funded_account: BankAccount) -> None:
    """Verify deposit and withdraw update balance using the fixture."""
    assert funded_account.deposit(50.0) == 150.0
    assert funded_account.withdraw(30.0) == 120.0
    assert funded_account.balance == 120.0


def test_invalid_amount_raises(funded_account: BankAccount) -> None:
    """Verify InvalidAmountError is raised for non-positive amounts."""
    with pytest.raises(InvalidAmountError):
        funded_account.deposit(0)

    with pytest.raises(InvalidAmountError):
        funded_account.withdraw(-25.0)


def test_insufficient_funds_raises(funded_account: BankAccount) -> None:
    """Verify InsufficientFundsError is raised when withdrawing above balance."""
    with pytest.raises(InsufficientFundsError):
        funded_account.withdraw(500.0)
