"""Calculator with try / except / else / finally validation and full type hints."""

from typing import Callable


def add(a: float, b: float) -> float:
    return a + b


def subtract(a: float, b: float) -> float:
    return a - b


def multiply(a: float, b: float) -> float:
    return a * b


def divide(a: float, b: float) -> float:
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return a / b


OPERATIONS: dict[str, Callable[[float, float], float]] = {
    "+": add,
    "-": subtract,
    "*": multiply,
    "/": divide,
}


def run_calculation(raw_a: str, op: str, raw_b: str) -> float | None:
    """Validate inputs, perform calculation, and demonstrate try/except/else/finally."""
    result: float | None = None
    try:
        a = float(raw_a)
        b = float(raw_b)
        if op not in OPERATIONS:
            raise ValueError(f"Unsupported operator: {op!r}")
        result = OPERATIONS[op](a, b)
    except ValueError as exc:
        print(f"[Validation Error] {exc}")
    except ZeroDivisionError as exc:
        print(f"[Math Error] {exc}")
    else:
        print(f"[Success] {raw_a} {op} {raw_b} = {result}")
    finally:
        print("[Finally] Calculation attempt finished.\n")
    return result


if __name__ == "__main__":
    run_calculation("10", "+", "5")
    run_calculation("10", "/", "0")
    run_calculation("abc", "*", "3")
    run_calculation("8", "^", "2")
