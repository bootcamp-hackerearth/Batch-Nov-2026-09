"""Apply @logged, @timed, and @retry(max_attempts) to sample functions and test them."""

import time
from decorators import logged, retry, timed


@logged
def add(a: int, b: int) -> int:
    """Return the sum of a and b."""
    return a + b


@timed
def compute_sum(n: int) -> int:
    """Sum numbers from 1 to n with a brief simulated delay."""
    time.sleep(0.05)
    return sum(range(1, n + 1))


_attempts = 0


@logged
@timed
@retry(max_attempts=3, delay=0.05)
def flaky_operation(succeed_on_attempt: int = 2) -> str:
    """Simulate an operation that fails until `succeed_on_attempt`."""
    global _attempts
    _attempts += 1
    if _attempts < succeed_on_attempt:
        raise RuntimeError("Temporary failure")
    return "Success!"


def run_tests() -> None:
    """Test all decorated functions."""
    assert add(3, 4) == 7
    assert compute_sum(100) == 5050

    global _attempts
    _attempts = 0
    assert flaky_operation(succeed_on_attempt=2) == "Success!"

    _attempts = 0
    try:
        flaky_operation(succeed_on_attempt=5)
        assert False, "Expected RuntimeError when max_attempts is exceeded"
    except RuntimeError:
        print("Verified: flaky_operation raised RuntimeError after max_attempts.")

    print("\nAll decorator tests passed!")


if __name__ == "__main__":
    run_tests()
