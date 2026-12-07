"""Infinite Fibonacci generator consumed with itertools.islice."""

from itertools import islice
from typing import Iterator


def fibonacci() -> Iterator[int]:
    """Yield an infinite sequence of Fibonacci numbers."""
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b


if __name__ == "__main__":
    first_10 = list(islice(fibonacci(), 10))
    print("First 10 Fibonacci numbers:", first_10)

    slice_5_to_10 = list(islice(fibonacci(), 5, 10))
    print("Fibonacci numbers [5:10]:  ", slice_5_to_10)
