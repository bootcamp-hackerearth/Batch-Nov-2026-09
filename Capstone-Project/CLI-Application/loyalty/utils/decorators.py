"""Decorators for function execution monitoring."""

import logging

from functools import wraps
from time import perf_counter


logger = logging.getLogger(__name__)


def log_execution(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        logger.info(
            "Executing function: %s",
            func.__name__
        )

        start = perf_counter()

        try:
            result = func(*args, **kwargs)

            logger.info(
                "Completed: %s",
                func.__name__
            )

            return result

        except Exception:

            logger.exception(
                "Failed: %s",
                func.__name__
            )

            raise

        finally:

            elapsed = perf_counter() - start

            logger.info(
                "%s execution time: %.6f seconds",
                func.__name__,
                elapsed
            )

    return wrapper