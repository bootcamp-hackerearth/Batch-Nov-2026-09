"""Custom exceptions for loyalty business rules."""


class LoyaltyError(ValueError):
    """Base exception for loyalty operations."""


class InvalidAmountError(LoyaltyError):
    """Raised when a purchase amount is invalid."""


class InvalidPointsError(LoyaltyError):
    """Raised when points violate redemption rules."""


class InsufficientPointsError(LoyaltyError):
    """Raised when available points are insufficient."""


class InvalidCouponError(LoyaltyError):
    """Raised when a coupon is invalid."""


class DuplicateTransactionError(LoyaltyError):
    """Raised when a transaction is repeated."""
class InvalidLedgerEntryError(LoyaltyError):
    """Raised when a ledger entry violates business rules."""