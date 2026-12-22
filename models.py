"""Data models, validation helpers, and domain exceptions for the UET Library Management System."""

from __future__ import annotations

from dataclasses import dataclass, field


class LibraryError(Exception):
    """Base exception for all library domain errors."""


class ValidationError(LibraryError):
    """Raised when input data fails format or range validation."""


class CapacityExceededError(LibraryError):
    """Raised when adding a book or member exceeds system capacity."""


class DuplicateISBNError(LibraryError):
    """Raised when attempting to add a book with an existing ISBN."""


class DuplicateTitleError(LibraryError):
    """Raised when attempting to add a book with an existing normalized title."""


class DuplicateMemberError(LibraryError):
    """Raised when attempting to add a member with an existing member ID."""


class BookNotFoundError(LibraryError):
    """Raised when a requested book ISBN cannot be found."""


class MemberNotFoundError(LibraryError):
    """Raised when a requested member ID cannot be found."""


class BookUnavailableError(LibraryError):
    """Raised when no copies of a requested book are available to borrow."""


class BorrowLimitExceededError(LibraryError):
    """Raised when a member attempts to borrow more than the allowed limit."""


class DuplicateBorrowError(LibraryError):
    """Raised when a member attempts to borrow a book they already hold."""


class BookNotBorrowedError(LibraryError):
    """Raised when a member attempts to return a book they have not borrowed."""


class BookCurrentlyBorrowedError(LibraryError):
    """Raised when attempting to remove a book that still has borrowed copies."""


def normalize_text(value: str) -> str:
    """Normalize a title or author string for exact case- and whitespace-insensitive indexing.

    Trims leading/trailing whitespace, converts to lowercase, and collapses
    repeated internal whitespace into a single space.
    """
    if not isinstance(value, str):
        raise TypeError("Text value must be a string.")
    return " ".join(value.strip().lower().split())


def validate_isbn(isbn: str) -> bool:
    """Return True if isbn is a valid 13-digit numeric string."""
    return isinstance(isbn, str) and len(isbn) == 13 and isbn.isdigit()


def _require_non_empty_string(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} must be a non-empty string.")
    return value.strip()


def _require_int(value: int, field_name: str) -> int:
    # In Python, bool is a subclass of int, so reject booleans explicitly.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field_name} must be an integer.")
    return value


@dataclass
class Book:
    """Represents a book record stored in the library catalogue."""

    isbn: str
    title: str
    author: str
    year: int
    category: str
    total_copies: int
    available_copies: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.isbn, str):
            raise ValidationError("ISBN must be a 13-digit string.")
        self.isbn = self.isbn.strip()
        if not validate_isbn(self.isbn):
            raise ValidationError(
                f"Invalid ISBN '{self.isbn}': expected a 13-digit numeric string."
            )

        self.title = _require_non_empty_string(self.title, "Title")
        self.author = _require_non_empty_string(self.author, "Author")
        self.category = _require_non_empty_string(self.category, "Category")
        self.year = _require_int(self.year, "Year")
        self.total_copies = _require_int(self.total_copies, "Total copies")

        if self.total_copies <= 0:
            raise ValidationError("Total copies must be a positive integer.")

        if self.available_copies is None:
            self.available_copies = self.total_copies
        else:
            self.available_copies = _require_int(
                self.available_copies, "Available copies"
            )
            if not (0 <= self.available_copies <= self.total_copies):
                raise ValidationError(
                    "Available copies must be between 0 and total copies."
                )


@dataclass
class Member:
    """Represents a registered library member."""

    member_id: str
    name: str
    member_type: str = "student"
    borrowed_books: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.member_id = _require_non_empty_string(self.member_id, "Member ID")
        self.name = _require_non_empty_string(self.name, "Member name")
        self.member_type = _require_non_empty_string(self.member_type, "Member type")

        if not isinstance(self.borrowed_books, list):
            raise ValidationError("borrowed_books must be a Python list of ISBNs.")
        for isbn in self.borrowed_books:
            if not validate_isbn(isbn):
                raise ValidationError(
                    f"Invalid borrowed ISBN '{isbn}': expected a 13-digit string."
                )
