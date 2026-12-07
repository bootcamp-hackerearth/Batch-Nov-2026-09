"""Closure that returns a multiplier function."""

from typing import Callable


def make_multiplier(factor: float) -> Callable[[float], float]:
    """Return a function that multiplies its input by `factor`."""

    def multiply(value: float) -> float:
        """Multiply `value` by the captured `factor`."""
        return value * factor

    return multiply


if __name__ == "__main__":
    double = make_multiplier(2)
    triple = make_multiplier(3)
    half = make_multiplier(0.5)

    print("double(7) =", double(7))
    print("triple(7) =", triple(7))
    print("half(7)   =", half(7))
