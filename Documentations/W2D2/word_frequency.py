"""Word-frequency counter for a text file that prints the top 10 words."""

import re
from collections import Counter
from pathlib import Path


def count_words_in_file(filepath: Path) -> Counter:
    """Read a text file and return a Counter of lowercase word frequencies."""
    text = filepath.read_text(encoding="utf-8").lower()
    words = re.findall(r"\b[a-z']+\b", text)
    return Counter(words)


def main() -> None:
    """Count words in sample.txt and print the top 10 most frequent words."""
    sample_path = Path(__file__).parent / "sample.txt"
    counts = count_words_in_file(sample_path)

    print(f"Top 10 words in {sample_path.name}:")
    for rank, (word, freq) in enumerate(counts.most_common(10), start=1):
        print(f"  {rank:>2}. {word:<15} {freq}")


if __name__ == "__main__":
    main()
