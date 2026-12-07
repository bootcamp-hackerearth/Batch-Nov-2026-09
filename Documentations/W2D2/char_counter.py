"""Count characters in a string using collections.Counter."""

from collections import Counter


def count_characters(text: str, ignore_spaces: bool = False) -> Counter:
    """Return a Counter mapping each character to its frequency."""
    if ignore_spaces:
        text = text.replace(" ", "")
    return Counter(text)


def main() -> None:
    """Run character counting demonstrations."""
    sample = "hello world, welcome to python"
    counts = count_characters(sample, ignore_spaces=True)

    print(f"Input: {sample!r}")
    print("Character counts:", dict(counts))
    print("Top 5 most common characters:", counts.most_common(5))


if __name__ == "__main__":
    main()
