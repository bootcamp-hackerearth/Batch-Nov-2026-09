"""External API client with timeout and retry."""

from typing import Any
from time import sleep

import requests


def fetch_json(
    url: str,
    timeout: float = 5.0,
    max_attempts: int = 3
) -> dict[str, Any]:

    if max_attempts < 1:
        raise ValueError("At least one attempt is required")

    if timeout <= 0:
        raise ValueError("Timeout must be positive")

    for attempt in range(1, max_attempts + 1):

        try:

            response = requests.get(
                url,
                timeout=timeout
            )

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object")

            return data

        except (requests.Timeout,
                requests.ConnectionError) as error:

            if attempt == max_attempts:

                raise ConnectionError(
                    "API request failed after retries"
                ) from error

            sleep(2 ** (attempt - 1))

        except requests.RequestException as error:

            raise ConnectionError(
                "API request failed"
            ) from error

    raise ConnectionError("API request failed")