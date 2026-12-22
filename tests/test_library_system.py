"""Integration tests for LibrarySystem book, member, search, and removal workflows."""

from __future__ import annotations

import unittest

from library_system import LibrarySystem
from models import (
    Book,
    BookCurrentlyBorrowedError,
    BookNotFoundError,
    CapacityExceededError,
    DuplicateISBNError,
    DuplicateMemberError,
    DuplicateTitleError,
    Member,
    ValidationError,
    normalize_text,
)


def make_sample_book(index: int, author: str | None = None, copies: int = 3) -> Book:
    return Book(
        isbn=f"978000000{index:04d}",
        title=f"Sample Book {index}",
        author=author or f"Author {index}",
        year=2020 + (index % 5),
        category="Computer Science",
        total_copies=copies,
    )


class TestLibrarySystem(unittest.TestCase):
    def test_add_book_updates_all_three_structures_and_searches(self) -> None:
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

        # Verify AVL, title index, and author index directly
        self.assertEqual(len(lib.books), 1)
        self.assertEqual(lib.title_index.search("clean code"), book.isbn)
        author_list = lib.author_index.search("robert martin")
        self.assertIsNotNone(author_list)
        self.assertEqual(author_list.to_list(), [book.isbn])

        # Verify all three search methods with case/whitespace normalization
        self.assertEqual(lib.search_by_isbn("9780132350884"), book)
        self.assertEqual(lib.search_by_title("  CLEAN   code  "), book)
        self.assertEqual(lib.search_by_author("  robert   MARTIN "), [book])

        # Verify missing searches
        self.assertIsNone(lib.search_by_isbn("9780000009999"))
        self.assertIsNone(lib.search_by_title("Unknown Title"))
        self.assertEqual(lib.search_by_author("Unknown Author"), [])

    def test_multiple_books_same_author_and_coordinated_removal(self) -> None:
        lib = LibrarySystem()
        b1 = make_sample_book(1, author="Martin Fowler")
        b2 = make_sample_book(2, author="  martin   FOWLER ")
        lib.add_book(b1)
        lib.add_book(b2)

        by_author = lib.search_by_author("martin fowler")
        self.assertEqual([b.isbn for b in by_author], [b1.isbn, b2.isbn])

        # Remove first book: author remains with second ISBN
        removed = lib.remove_book(b1.isbn)
        self.assertEqual(removed, b1)
        self.assertIsNone(lib.search_by_isbn(b1.isbn))
        self.assertIsNone(lib.search_by_title(b1.title))
        self.assertEqual(lib.search_by_author("Martin Fowler"), [b2])

        # Remove second book: author key is removed from author_index
        lib.remove_book(b2.isbn)
        self.assertEqual(lib.search_by_author("Martin Fowler"), [])
        self.assertIsNone(lib.author_index.search(normalize_text("Martin Fowler")))

        with self.assertRaises(BookNotFoundError):
            lib.remove_book(b2.isbn)

    def test_reject_duplicate_isbn_and_duplicate_title(self) -> None:
        lib = LibrarySystem()
        lib.add_book(make_sample_book(1))

        with self.assertRaises(DuplicateISBNError):
            lib.add_book(
                Book(
                    isbn="9780000000001",
                    title="Different Title",
                    author="Other Author",
                    year=2021,
                    category="CS",
                    total_copies=2,
                )
            )

        with self.assertRaises(DuplicateTitleError):
            lib.add_book(
                Book(
                    isbn="9780000000002",
                    title="  sample   BOOK  1 ",
                    author="Other Author",
                    year=2021,
                    category="CS",
                    total_copies=2,
                )
            )

    def test_add_and_get_member_and_reject_duplicate(self) -> None:
        lib = LibrarySystem()
        member = Member(member_id="2025-EE-064", name="Hamza Ali")
        lib.add_member(member)
        self.assertEqual(lib.get_member("2025-EE-064"), member)
        self.assertIsNone(lib.get_member("2025-EE-999"))

        with self.assertRaises(DuplicateMemberError):
            lib.add_member(Member(member_id="2025-EE-064", name="Another Name"))

    def test_capacity_limits_enforced(self) -> None:
        lib = LibrarySystem()
        for i in range(LibrarySystem.MAX_BOOKS):
            lib.add_book(make_sample_book(i))
        with self.assertRaises(CapacityExceededError):
            lib.add_book(make_sample_book(LibrarySystem.MAX_BOOKS + 1))

        for i in range(LibrarySystem.MAX_MEMBERS):
            lib.add_member(Member(member_id=f"2025-EE-{i:03d}", name=f"Student {i}"))
        with self.assertRaises(CapacityExceededError):
            lib.add_member(Member(member_id="2025-EE-999", name="Overflow Student"))

    def test_cannot_remove_currently_borrowed_book(self) -> None:
        lib = LibrarySystem()
        book = make_sample_book(1, copies=2)
        member = Member(member_id="2025-EE-001", name="Student 1")
        lib.add_book(book)
        lib.add_member(member)

        lib.borrow_book(member.member_id, book.isbn)
        with self.assertRaises(BookCurrentlyBorrowedError):
            lib.remove_book(book.isbn)

        lib.return_book(member.member_id, book.isbn)
        removed = lib.remove_book(book.isbn)
        self.assertEqual(removed, book)

    def test_validation_errors(self) -> None:
        with self.assertRaises(ValidationError):
            Book(
                isbn="12345",
                title="Bad ISBN",
                author="Author",
                year=2020,
                category="CS",
                total_copies=1,
            )
        with self.assertRaises(ValidationError):
            Book(
                isbn="9780000000001",
                title="Zero Copies",
                author="Author",
                year=2020,
                category="CS",
                total_copies=0,
            )


if __name__ == "__main__":
    unittest.main()
