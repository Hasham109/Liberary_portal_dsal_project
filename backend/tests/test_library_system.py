"""Integration tests for LibrarySystem workflows and data-structure synchronization."""

from __future__ import annotations

import pytest

from app.dsa.normalization import normalize_text
from app.library_system import LibrarySystem
from app.models import (
    MAX_BOOKS,
    MAX_MEMBERS,
    Book,
    BookCurrentlyBorrowedError,
    BookNotBorrowedError,
    BookNotFoundError,
    BookUnavailableError,
    BorrowLimitExceededError,
    CapacityExceededError,
    DuplicateBorrowError,
    DuplicateISBNError,
    DuplicateMemberError,
    DuplicateTitleError,
    Member,
    MemberNotFoundError,
    ValidationError,
)


def make_book(index: int, author: str | None = None, copies: int = 3) -> Book:
    return Book(
        isbn=f"978000000{index:04d}",
        title=f"Sample Book {index}",
        author=author or f"Author {index}",
        year=2020 + (index % 5),
        category="CS",
        total_copies=copies,
    )


def test_add_book_updates_all_structures_and_searches() -> None:
    lib = LibrarySystem()
    book = Book(
        isbn="9780132350884",
        title="Clean Code",
        author="Robert Martin",
        year=2008,
        category="Programming",
        total_copies=4,
    )
    lib.add_book(book)

    assert len(lib.books) == 1
    assert lib.title_index.search("clean code") == book.isbn
    author_list = lib.author_index.search("robert martin")
    assert author_list is not None and author_list.to_list() == [book.isbn]

    assert lib.search_by_isbn("9780132350884") == book
    assert lib.search_by_title("  CLEAN   code ") == book
    assert lib.search_by_author("  robert   MARTIN ") == [book]
    assert lib.search_by_title("Missing") is None
    assert lib.search_by_author("Missing") == []


def test_update_book_synchronizes_title_author_and_copies() -> None:
    lib = LibrarySystem()
    book = make_book(1, author="Old Author", copies=3)
    member = Member(member_id="2025-EE-064", name="Hamza")
    lib.add_book(book)
    lib.add_member(member)
    lib.borrow_book(member.member_id, book.isbn)

    # Cannot reduce total_copies below borrowed count (1)
    with pytest.raises(ValidationError):
        lib.update_book(book.isbn, total_copies=0)

    updated = lib.update_book(
        book.isbn,
        title="New Title",
        author="New Author",
        total_copies=5,
    )
    assert updated.available_copies == 4
    assert lib.search_by_title("Sample Book 1") is None
    assert lib.search_by_title("new title") == updated
    assert lib.search_by_author("Old Author") == []
    assert lib.author_index.search(normalize_text("Old Author")) is None
    assert lib.search_by_author("new author") == [updated]


def test_coordinated_remove_book_and_borrowed_guard() -> None:
    lib = LibrarySystem()
    b1 = make_book(1, author="Martin Fowler", copies=2)
    b2 = make_book(2, author="Martin Fowler", copies=2)
    member = Member(member_id="2025-EE-001", name="Student 1")
    lib.add_book(b1)
    lib.add_book(b2)
    lib.add_member(member)

    lib.borrow_book(member.member_id, b1.isbn)
    with pytest.raises(BookCurrentlyBorrowedError):
        lib.remove_book(b1.isbn)

    lib.return_book(member.member_id, b1.isbn)
    assert lib.remove_book(b1.isbn) == b1
    assert lib.search_by_isbn(b1.isbn) is None
    assert lib.search_by_title(b1.title) is None
    assert lib.search_by_author("Martin Fowler") == [b2]

    lib.remove_book(b2.isbn)
    assert lib.author_index.search("martin fowler") is None
    with pytest.raises(BookNotFoundError):
        lib.remove_book(b2.isbn)


def test_duplicate_and_capacity_policies() -> None:
    lib = LibrarySystem()
    lib.add_book(make_book(1))

    with pytest.raises(DuplicateISBNError):
        lib.add_book(
            Book(
                isbn="9780000000001",
                title="Another",
                author="Other",
                year=2021,
                category="CS",
                total_copies=1,
            )
        )
    with pytest.raises(DuplicateTitleError):
        lib.add_book(
            Book(
                isbn="9780000000002",
                title="  sample   BOOK  1 ",
                author="Other",
                year=2021,
                category="CS",
                total_copies=1,
            )
        )

    for i in range(2, MAX_BOOKS + 1):
        lib.add_book(make_book(i))
    with pytest.raises(CapacityExceededError):
        lib.add_book(make_book(MAX_BOOKS + 1))

    lib.add_member(Member(member_id="2025-EE-001", name="S1"))
    with pytest.raises(DuplicateMemberError):
        lib.add_member(Member(member_id="2025-EE-001", name="Dup"))
    for i in range(2, MAX_MEMBERS + 1):
        lib.add_member(Member(member_id=f"2025-EE-{i:03d}", name=f"S{i}"))
    with pytest.raises(CapacityExceededError):
        lib.add_member(Member(member_id="2025-EE-999", name="Overflow"))


def test_borrow_and_return_rules() -> None:
    lib = LibrarySystem()
    member = Member(member_id="2025-EE-064", name="Hamza")
    lib.add_member(member)
    for i in range(1, 7):
        lib.add_book(make_book(i, copies=2))
    lib.add_book(make_book(7, copies=1))

    with pytest.raises(MemberNotFoundError):
        lib.borrow_book("missing", "9780000000001")
    with pytest.raises(BookNotFoundError):
        lib.borrow_book(member.member_id, "9789999999999")

    for i in range(1, 6):
        lib.borrow_book(member.member_id, f"978000000{i:04d}")
    assert len(member.borrowed_books) == 5

    # 6th book rejected
    with pytest.raises(BorrowLimitExceededError):
        lib.borrow_book(member.member_id, "9780000000006")
    assert lib.search_by_isbn("9780000000006").available_copies == 2  # type: ignore[union-attr]

    # Return 1 book, then test duplicate borrow and unavailable book
    lib.return_book(member.member_id, "9780000000001")
    assert lib.search_by_isbn("9780000000001").available_copies == 2  # type: ignore[union-attr]

    with pytest.raises(BookNotBorrowedError):
        lib.return_book(member.member_id, "9780000000001")

    with pytest.raises(DuplicateBorrowError):
        lib.borrow_book(member.member_id, "9780000000002")

    m2 = Member(member_id="2025-EE-065", name="Ayesha")
    lib.add_member(m2)
    lib.borrow_book(member.member_id, "9780000000007")
    with pytest.raises(BookUnavailableError):
        lib.borrow_book(m2.member_id, "9780000000007")
