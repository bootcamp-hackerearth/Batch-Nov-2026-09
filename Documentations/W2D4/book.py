"""Book class with class counter, @classmethod constructor, and @staticmethod validator."""

from datetime import datetime


class Book:
    """Represents a book with title, author, and publication year."""

    total_books: int = 0

    def __init__(self, title: str, author: str, year: int) -> None:
        if not self.is_valid_year(year):
            raise ValueError(f"Invalid publication year: {year}")
        self.title = title
        self.author = author
        self.year = year
        Book.total_books += 1

    @classmethod
    def from_string(cls, book_str: str) -> "Book":
        """Create a Book instance from a 'Title | Author | Year' string."""
        parts = [part.strip() for part in book_str.split("|")]
        if len(parts) != 3:
            raise ValueError(
                f"Expected 'Title | Author | Year', got: {book_str!r}"
            )
        title, author, year_str = parts
        return cls(title, author, int(year_str))

    @staticmethod
    def is_valid_year(year: int) -> bool:
        """Return True if year is between 1450 and the current year."""
        current_year = datetime.now().year
        return isinstance(year, int) and 1450 <= year <= current_year

    def __repr__(self) -> str:
        return f"Book(title={self.title!r}, author={self.author!r}, year={self.year})"


if __name__ == "__main__":
    b1 = Book("1984", "George Orwell", 1949)
    b2 = Book.from_string("Clean Code | Robert C. Martin | 2008")
    print(b1)
    print(b2)
    print("Total books created:", Book.total_books)
