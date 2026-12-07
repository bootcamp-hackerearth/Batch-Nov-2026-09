"""Demonstration of local, enclosing, and global scope using `global` and `nonlocal`."""

counter = 0  # Global variable


def demonstrate_local_vs_global() -> None:
    """Show how local variables shadow globals without modifying them."""
    counter = 100  # Local variable shadowing global `counter`
    print(f"[local_vs_global] Inside function, local counter = {counter}")


def increment_global_counter(step: int = 1) -> None:
    """Modify the global `counter` variable using the `global` keyword."""
    global counter
    counter += step
    print(f"[increment_global] Global counter incremented by {step} -> {counter}")


def make_accumulator(start: int = 0):
    """Create a stateful accumulator function using `nonlocal`."""
    total = start  # Enclosing scope variable

    def add_value(amount: int) -> int:
        """Add `amount` to the enclosing `total` and return the new total."""
        nonlocal total
        total += amount
        return total

    return add_value


def main() -> None:
    """Run all scope demonstrations."""
    print(f"Initial global counter: {counter}")

    demonstrate_local_vs_global()
    print(f"After demonstrate_local_vs_global(), global counter is still: {counter}")

    increment_global_counter(5)
    increment_global_counter(3)
    print(f"Final global counter: {counter}\n")

    acc = make_accumulator(10)
    print("Accumulator starting at 10:")
    print(f"  +5  -> {acc(5)}")
    print(f"  +12 -> {acc(12)}")
    print(f"  -3  -> {acc(-3)}")


if __name__ == "__main__":
    main()
