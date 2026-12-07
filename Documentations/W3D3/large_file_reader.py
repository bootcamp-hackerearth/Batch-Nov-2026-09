"""Read a large file line by line using a generator."""

from pathlib import Path
from typing import Iterator


def read_lines(filepath: Path) -> Iterator[str]:
    """Yield stripped lines from `filepath` one at a time without loading the whole file."""
    with filepath.open("r", encoding="utf-8") as file:
        for line in file:
            yield line.rstrip("\r\n")


if __name__ == "__main__":
    sample_file = Path(__file__).parent / "sample_log.txt"
    print(f"Streaming lines from {sample_file.name}:")
    for line_no, line in enumerate(read_lines(sample_file), start=1):
        print(f"  {line_no}: {line}")
