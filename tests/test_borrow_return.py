"""Unit tests for borrow and return workflows and inventory/limit invariants."""

from __future__ import annotations

import unittest

from library_system import LibrarySystem
from models import (
    Book,
    BookNotBorrowedError,
    BookNotFoundError,
    BookUnavailableError,
    BorrowLimitExceededError,
    DuplicateBorrowError,
    Member,
    MemberNotFoundError,
)


def make_book(index: int, copies: int = 2) -> Book:
    return Book(
        isbn=f"978100000{index:04d}",
        title=f"Borrowable Book {index}",
        author=f"Author {index}",
        year=2022,
        category="Engineering",
        total_copies=copies,
    )


class TestBorrowAndReturn(unittest.TestCase):
    def test_successful_borrow_and_return(self) -> None:
        lib = LibrarySystem()
        book = make_book(1, copies=2)
        member = Member(member_id="2025-EE-064", name="Ayesha Khan")
        lib.add_book(book)
        lib.add_member(member)

        lib.borrow_book(member.member_id, book.isbn)
        self.assertEqual(book.available_copies, 1)
        self.assertEqual(member.borrowed_books, [book.isbn])
        self.assertEqual(lib.list_borrowed_books(member.member_id), [book])

        lib.return_book(member.member_id, book.isbn)
        self.assertEqual(book.available_copies, 2)
        self.assertEqual(member.borrowed_books, [])
        self.assertEqual(lib.list_borrowed_books(member.member_id), [])

    def test_reject_missing_member_or_book(self) -> None:
        lib = LibrarySystem()
        book = make_book(1)
        member = Member(member_id="2025-EE-064", name="Ayesha Khan")
        lib.add_book(book)
        lib.add_member(member)

        with self.assertRaises(MemberNotFoundError):
            lib.borrow_book("missing-id", book.isbn)
        with self.assertRaises(BookNotFoundError):
            lib.borrow_book(member.member_id, "9789999999999")
        with self.assertRaises(MemberNotFoundError):
            lib.return_book("missing-id", book.isbn)
        with self.assertRaises(BookNotFoundError):
            lib.return_book(member.member_id, "9789999999999")

        self.assertEqual(book.available_copies, 2)
        self.assertEqual(member.borrowed_books, [])

    def test_reject_unavailable_book(self) -> None:
        lib = LibrarySystem()
        book = make_book(1, copies=1)
        m1 = Member(member_id="2025-EE-001", name="Student 1")
        m2 = Member(member_id="2025-EE-002", name="Student 2")
        lib.add_book(book)
        lib.add_member(m1)
        lib.add_member(m2)

        lib.borrow_book(m1.member_id, book.isbn)
        self.assertEqual(book.available_copies, 0)

        with self.assertRaises(BookUnavailableError):
            lib.borrow_book(m2.member_id, book.isbn)

        self.assertEqual(book.available_copies, 0)
        self.assertEqual(m2.borrowed_books, [])

    def test_reject_sixth_borrowed_book(self) -> None:
        lib = LibrarySystem()
        member = Member(member_id="2025-EE-064", name="Hamza")
        lib.add_member(member)

        for i in range(1, 7):
            lib.add_book(make_book(i, copies=1))

        for i in range(1, 6):
            lib.borrow_book(member.member_id, f"978100000{i:04d}")

        self.assertEqual(len(member.borrowed_books), 5)

        sixth_isbn = "9781000000006"
        with self.assertRaises(BorrowLimitExceededError):
            lib.borrow_book(member.member_id, sixth_isbn)

        # Ensure failed 6th borrow left both book and member unchanged
        self.assertEqual(len(member.borrowed_books), 5)
        self.assertEqual(lib.search_by_isbn(sixth_isbn).available_copies, 1)

    def test_reject_duplicate_borrow_by_same_member(self) -> None:
        lib = LibrarySystem()
        book = make_book(1, copies=3)
        member = Member(member_id="2025-EE-064", name="Hamza")
        lib.add_book(book)
        lib.add_member(member)

        lib.borrow_book(member.member_id, book.isbn)
        with self.assertRaises(DuplicateBorrowError):
            lib.borrow_book(member.member_id, book.isbn)

        self.assertEqual(book.available_copies, 2)
        self.assertEqual(member.borrowed_books, [book.isbn])

    def test_reject_returning_unborrowed_book(self) -> None:
        lib = LibrarySystem()
        book = make_book(1, copies=2)
        member = Member(member_id="2025-EE-064", name="Hamza")
        lib.add_book(book)
        lib.add_member(member)

        with self.assertRaises(BookNotBorrowedError):
            lib.return_book(member.member_id, book.isbn)

        self.assertEqual(book.available_copies, 2)
        self.assertEqual(member.borrowed_books, [])


if __name__ == "__main__":
    unittest.main()
