def is_palindrome(text: str) -> bool:
    cleaned = "".join(ch.lower() for ch in text if ch.isalnum())
    return cleaned == cleaned[::-1]


def word_count(text: str) -> int:
    return len(text.split())


def to_title_case(text: str) -> str:
    return " ".join(word.capitalize() for word in text.split())


if __name__ == "__main__":
    sample = "Madam, in Eden, I'm Adam"
    print("Palindrome:", is_palindrome(sample))
    print("Word count:", word_count("python string utilities practice"))
    print("Title case:", to_title_case("hello world from python"))