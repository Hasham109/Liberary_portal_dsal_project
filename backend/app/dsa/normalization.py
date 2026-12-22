"""Text normalization and ISBN validation helpers for the library indexes."""

from __future__ import annotations


def normalize_text(value: str) -> str:
    """Normalize a title or author string for exact hash-table indexing.

    Inputs:
        value: Raw string entered by a user or loaded from storage.
    Returns:
        A lowercase string with leading/trailing spaces removed and
        repeated internal whitespace collapsed to a single space.
    Steps:
        1. Verify that the input is a string.
        2. Strip outer whitespace and convert to lowercase.
        3. Split on whitespace and rejoin with single spaces.
    Time Complexity:
        O(m), where m is the length of the input string.
    """
    if not isinstance(value, str):
        raise TypeError("Text value must be a string.")
    return " ".join(value.strip().lower().split())


def validate_isbn(isbn: str) -> bool:
    """Check whether an ISBN is a valid 13-digit numeric string.

    Inputs:
        isbn: Candidate ISBN value.
    Returns:
        True if isbn is a string of exactly 13 ASCII decimal digits, else False.
    Steps:
        1. Confirm isbn is a str instance.
        2. Confirm length is 13.
        3. Confirm every character is an ASCII digit ('0'-'9').
    Time Complexity:
        O(1) (fixed 13-character check).
    """
    if not isinstance(isbn, str) or len(isbn) != 13:
        return False
    return isbn.isascii() and isbn.isdigit()
