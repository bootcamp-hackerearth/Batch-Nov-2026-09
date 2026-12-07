"""Generator that yields even numbers."""

from typing import Iterator


def even_numbers(limit: int | None = None) -> Iterator[int]:
    """Yield even integers starting from 0, optionally up to `limit` (inclusive)."""
    num = 0
    while limit is None or num <= limit:
        yield num
        num += 2


if __name__ == "__main__":
    print("Even numbers up to 10:", list(even_numbers(10)))

    gen = even_numbers()
    first_five = [next(gen) for _ in range(5)]
    print("First 5 from infinite generator:", first_five)
