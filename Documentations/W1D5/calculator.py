"""Modular CLI Calculator with documented functions."""


def add(a: float, b: float) -> float:
    """Return the sum of two numbers."""
    return a + b


def subtract(a: float, b: float) -> float:
    """Return the difference of two numbers (a - b)."""
    return a - b


def multiply(a: float, b: float) -> float:
    """Return the product of two numbers."""
    return a * b


def divide(a: float, b: float) -> float:
    """Return the quotient of two numbers (a / b).

    Raises:
        ZeroDivisionError: If b is 0.
    """
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return a / b


def power(base: float, exponent: float) -> float:
    """Return base raised to the power of exponent."""
    return base ** exponent


def modulo(a: float, b: float) -> float:
    """Return the remainder of a divided by b.

    Raises:
        ZeroDivisionError: If b is 0.
    """
    if b == 0:
        raise ZeroDivisionError("Cannot modulo by zero.")
    return a % b


OPERATIONS = {
    "+": add,
    "-": subtract,
    "*": multiply,
    "/": divide,
    "**": power,
    "%": modulo,
}


def calculate(a: float, op: str, b: float) -> float:
    """Perform a calculation given two operands and an operator symbol.

    Args:
        a: The first operand.
        op: Operator string ('+', '-', '*', '/', '**', '%').
        b: The second operand.

    Returns:
        The numerical result of the operation.

    Raises:
        ValueError: If op is not a supported operator.
    """
    if op not in OPERATIONS:
        raise ValueError(f"Unsupported operator: {op!r}")
    return OPERATIONS[op](a, b)


def main() -> None:
    """Run an interactive calculator loop."""
    print("Simple Calculator (type 'q' to quit)")
    print("Supported operators: +, -, *, /, **, %")

    while True:
        raw_a = input("\nEnter first number (or 'q' to quit): ").strip()
        if raw_a.lower() == "q":
            print("Goodbye!")
            break

        op = input("Enter operator: ").strip()
        raw_b = input("Enter second number: ").strip()

        try:
            a = float(raw_a)
            b = float(raw_b)
            result = calculate(a, op, b)
            print(f"Result: {a} {op} {b} = {result}")
        except (ValueError, ZeroDivisionError) as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    main()
