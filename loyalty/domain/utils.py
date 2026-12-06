"""Small input-parsing helpers shared by the domain modules (pure functions)."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from domain.errors import InvalidInputError


def to_decimal(value, name="value"):
    """Convert to a finite Decimal or raise InvalidInputError."""
    if isinstance(value, bool):
        raise InvalidInputError(f"{name} must be a number")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise InvalidInputError(f"{name} must be a valid number")
    if not number.is_finite():
        raise InvalidInputError(f"{name} must be finite")
    return number


def to_date(value):
    """datetime / date / ISO string -> date.  None stays None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise InvalidInputError("date must be YYYY-MM-DD")
    raise InvalidInputError("invalid date")
