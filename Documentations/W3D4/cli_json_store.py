"""Store and load CLI data in a JSON file using `with` and type hints."""

import json
from pathlib import Path
from typing import Any


DATA_FILE = Path(__file__).parent / "cli_data.json"


def load_data(filepath: Path = DATA_FILE) -> list[dict[str, Any]]:
    """Load JSON records from `filepath`, returning an empty list if not found."""
    if not filepath.exists():
        return []
    with filepath.open("r", encoding="utf-8") as file:
        data: list[dict[str, Any]] = json.load(file)
        return data


def save_data(records: list[dict[str, Any]], filepath: Path = DATA_FILE) -> None:
    """Save JSON records to `filepath` using a context manager."""
    with filepath.open("w", encoding="utf-8") as file:
        json.dump(records, file, indent=2)


def add_entry(name: str, note: str, filepath: Path = DATA_FILE) -> list[dict[str, Any]]:
    """Append a new CLI entry and persist it to JSON."""
    records = load_data(filepath)
    records.append({"name": name, "note": note})
    save_data(records, filepath)
    return records


if __name__ == "__main__":
    updated = add_entry("W3D4", "Practiced try/except/else/finally and JSON storage")
    print("Stored JSON records:", updated)
