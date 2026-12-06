"""
Domain exceptions.  They all subclass ValueError, so code or tests that
use `pytest.raises(ValueError)` keep working, while new code can tell a
422 (invalid request) from a 409 (conflict) as the TDD API table requires.
"""


class LoyaltyError(ValueError):
    status_code = 400


class InvalidInputError(LoyaltyError):
    """HTTP 422 - the request itself is invalid."""
    status_code = 422


class ConflictError(LoyaltyError):
    """HTTP 409 - the request conflicts with current state."""
    status_code = 409


class InsufficientBalanceError(ConflictError):
    """T-03: redemption larger than the available balance -> 409."""


class StackingNotAllowedError(InvalidInputError):
    """T-05: coupon / points stacking rule violated -> 422."""


class CouponRejectedError(InvalidInputError):
    """A coupon failed a rule; `reason` holds the TDD reason string."""

    def __init__(self, reason, message=None):
        super().__init__(message or reason)
        self.reason = reason
