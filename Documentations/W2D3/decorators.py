"""Reusable decorators: @logged, @timed, and @retry(max_attempts)."""

import functools
import time
from typing import Any, Callable


def logged(func: Callable) -> Callable:
    """Log function calls, arguments, and return values."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        args_repr = [repr(a) for a in args]
        kwargs_repr = [f"{k}={v!r}" for k, v in kwargs.items()]
        signature = ", ".join(args_repr + kwargs_repr)
        print(f"[LOG] Calling {func.__name__}({signature})")
        result = func(*args, **kwargs)
        print(f"[LOG] {func.__name__} returned {result!r}")
        return result

    return wrapper


def timed(func: Callable) -> Callable:
    """Measure and print the execution time of a function."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            print(f"[TIMED] {func.__name__} took {elapsed:.6f}s")

    return wrapper


def retry(max_attempts: int = 3, delay: float = 0.1) -> Callable:
    """Retry a function up to `max_attempts` times if it raises an exception."""

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exc: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as exc:
                    last_exc = exc
                    print(
                        f"[RETRY] {func.__name__} failed on attempt "
                        f"{attempt}/{max_attempts}: {exc}"
                    )
                    if attempt < max_attempts and delay > 0:
                        time.sleep(delay)
            raise last_exc  # type: ignore[misc]

        return wrapper

    return decorator
