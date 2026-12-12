"""JSON file handling utilities."""

import json

from pathlib import Path
from datetime import date, datetime
from typing import Any


def serialize_object(obj: Any) -> Any:

    if isinstance(obj, (date, datetime)):
        return obj.isoformat()

    raise TypeError(
        f"Unsupported object type: {type(obj).__name__}"
    )


def save_json(
    file_path: str,
    data: dict[str, Any]
) -> None:

    path = Path(file_path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=4,
            default=serialize_object
        )


def load_json(file_path: str) -> dict[str, Any]:

    path = Path(file_path)

    if not path.exists():
        return {}

    with path.open(
        "r",
        encoding="utf-8"
    ) as file:

        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    return data