import hashlib
import re
from typing import Optional


class ContactHasher:
    """Normalises contact details, then hashes them with SHA-256.
    The raw mobile number and email are never stored."""

    _EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    _MOBILE = re.compile(r"[6-9]\d{9}")

    @classmethod
    def normalise_mobile(cls, raw: str) -> Optional[str]:
        digits = re.sub(r"\D", "", raw)                        # drop spaces, dashes, '+'
        if len(digits) == 12 and digits.startswith("91"):      # +91 prefix
            digits = digits[2:]
        elif len(digits) == 11 and digits.startswith("0"):     # trunk prefix 0
            digits = digits[1:]
        return digits if cls._MOBILE.fullmatch(digits) else None

    @classmethod
    def normalise_email(cls, raw: str) -> Optional[str]:
        email = raw.strip().lower()
        return email if len(email) <= 254 and cls._EMAIL.match(email) else None

    @staticmethod
    def sha256(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()