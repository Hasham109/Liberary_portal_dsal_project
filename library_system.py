"""Core LibrarySystem service coordinating AVL tree, hash tables, and linked lists."""

from __future__ import annotations

import csv
from pathlib import Path

from avl_tree import AVLTree
from hash_table import HashTable
from linked_list import ISBNLinkedList
from models import (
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
    normalize_text,
)


class LibrarySystem:
    """Coordinates the AVL book catalogue, title/author indexes, and member database."""

    MAX_BOOKS = 200
    MAX_MEMBERS = 50
    MAX_BORROWED_PER_MEMBER = 5

    def __init__(self) -> None:
        self.books: AVLTree = AVLTree()
        self.title_index: HashTable = HashTable()
        self.author_index: HashTable = HashTable()
        self.members: HashTable = HashTable()

    def add_book(self, book: Book) -> None:
        """Add a book to the AVL tree and synchronize title and author indexes."""
        if not isinstance(book, Book):
            raise ValidationError("Expected a Book instance.")

        if len(self.books) >= self.MAX_BOOKS:
            raise CapacityExceededError(
                f"Book catalogue capacity of {self.MAX_BOOKS} reached."
            )

        if self.books.search(book.isbn) is not None:
            raise DuplicateISBNError(f"Book with ISBN '{book.isbn}' already exists.")

        norm_title = normalize_text(book.title)
        norm_author = normalize_text(book.author)

        if self.title_index.contains(norm_title):
            raise DuplicateTitleError(
                f"A book with title '{book.title}' already exists."
            )

        # Insert across all three structures with rollback on unexpected failure.
        inserted_avl = False
        inserted_title = False
        created_author_list = False
        appended_author_isbn = False

        try:
            self.books.insert(book.isbn, book)
            inserted_avl = True

            self.title_index.insert(norm_title, book.isbn)
            inserted_title = True

            author_list = self.author_index.search(norm_author)
            if author_list is None:
                author_list = ISBNLinkedList()
                author_list.append(book.isbn)
                self.author_index.insert(norm_author, author_list)
                created_author_list = True
            else:
                author_list.append(book.isbn)
            appended_author_isbn = True
        except Exception:
            if appended_author_isbn:
                existing_list = self.author_index.search(norm_author)
                if existing_list is not None:
                    existing_list.remove(book.isbn)
                    if existing_list.is_empty():
                        self.author_index.delete(norm_author)
            elif created_author_list:
                self.author_index.delete(norm_author)
            if inserted_title:
                self.title_index.delete(norm_title)
            if inserted_avl:
                self.books.delete(book.isbn)
            raise

    def add_member(self, member: Member) -> None:
        """Register a new member in the member hash table."""
        if not isinstance(member, Member):
            raise ValidationError("Expected a Member instance.")

        if len(self.members) >= self.MAX_MEMBERS:
            raise CapacityExceededError(
                f"Member database capacity of {self.MAX_MEMBERS} reached."
            )

        if self.members.contains(member.member_id):
            raise DuplicateMemberError(
                f"Member with ID '{member.member_id}' already exists."
            )

        if len(member.borrowed_books) > self.MAX_BORROWED_PER_MEMBER:
            raise BorrowLimitExceededError(
                f"Member cannot start with more than {self.MAX_BORROWED_PER_MEMBER} borrowed books."
            )

        self.members.insert(member.member_id, member)

    def get_member(self, member_id: str) -> Member | None:
        """Return the Member matching member_id, or None if not found."""
        if not isinstance(member_id, str):
            raise ValidationError("Member ID must be a string.")
        return self.members.search(member_id.strip())

    def search_by_isbn(self, isbn: str) -> Book | None:
        """Search for a book directly in the AVL tree by 13-digit ISBN."""
        if not isinstance(isbn, str):
            raise ValidationError("ISBN must be a string.")
        return self.books.search(isbn.strip())

    def search_by_title(self, title: str) -> Book | None:
        """Search by exact normalized title: title hash table -> ISBN -> AVL tree."""
        norm_title = normalize_text(title)
        if not norm_title:
            return None
        isbn = self.title_index.search(norm_title)
        if isbn is None:
            return None
        return self.books.search(isbn)

    def search_by_author(self, author: str) -> list[Book]:
        """Search by exact normalized author: author hash -> ISBN list -> AVL tree."""
        norm_author = normalize_text(author)
        if not norm_author:
            return []
        isbn_list = self.author_index.search(norm_author)
        if isbn_list is None:
            return []

        results: list[Book] = []
        for isbn in isbn_list:
            book = self.books.search(isbn)
            if book is not None:
                results.append(book)
        return results

    def borrow_book(self, member_id: str, isbn: str) -> None:
        """Borrow one copy of a book for a member after validating all rules."""
        member = self.get_member(member_id)
        if member is None:
            raise MemberNotFoundError(f"Member '{member_id}' was not found.")

        book = self.search_by_isbn(isbn)
        if book is None:
            raise BookNotFoundError(f"Book with ISBN '{isbn}' was not found.")

        if book.available_copies <= 0:
            raise BookUnavailableError(
                f"No copies of '{book.title}' (ISBN {book.isbn}) are currently available."
            )

        if len(member.borrowed_books) >= self.MAX_BORROWED_PER_MEMBER:
            raise BorrowLimitExceededError(
                f"Member '{member.member_id}' has already reached the limit of "
                f"{self.MAX_BORROWED_PER_MEMBER} borrowed books."
            )

        if book.isbn in member.borrowed_books:
            raise DuplicateBorrowError(
                f"Member '{member.member_id}' has already borrowed ISBN '{book.isbn}'."
            )

        # All checks passed; update both records atomically.
        book.available_copies -= 1
        member.borrowed_books.append(book.isbn)

    def return_book(self, member_id: str, isbn: str) -> None:
        """Return a borrowed book from a member and restore copy availability."""
        member = self.get_member(member_id)
        if member is None:
            raise MemberNotFoundError(f"Member '{member_id}' was not found.")

        book = self.search_by_isbn(isbn)
        if book is None:
            raise BookNotFoundError(f"Book with ISBN '{isbn}' was not found.")

        if book.isbn not in member.borrowed_books:
            raise BookNotBorrowedError(
                f"Member '{member.member_id}' has not borrowed ISBN '{book.isbn}'."
            )

        if book.available_copies >= book.total_copies:
            raise ValidationError(
                f"Cannot return ISBN '{book.isbn}': available copies already equal total copies."
            )

        member.borrowed_books.remove(book.isbn)
        book.available_copies += 1

    def remove_book(self, isbn: str) -> Book:
        """Remove an unborrowed book from the AVL tree and both book indexes."""
        book = self.search_by_isbn(isbn)
        if book is None:
            raise BookNotFoundError(f"Book with ISBN '{isbn}' was not found.")

        if book.available_copies != book.total_copies:
            raise BookCurrentlyBorrowedError(
                f"Cannot remove '{book.title}' (ISBN {book.isbn}) while copies are borrowed."
            )

        norm_title = normalize_text(book.title)
        norm_author = normalize_text(book.author)

        self.books.delete(book.isbn)
        self.title_index.delete(norm_title)

        author_list = self.author_index.search(norm_author)
        if author_list is not None:
            author_list.remove(book.isbn)
            if author_list.is_empty():
                self.author_index.delete(norm_author)

        return book

    def list_all_books(self) -> list[Book]:
        """Return all books sorted in ascending ISBN order via AVL inorder traversal."""
        return self.books.inorder_traversal()

    def list_available_books(self) -> list[Book]:
        """Return all books with at least one available copy, sorted by ISBN."""
        return [
            book for book in self.books.inorder_traversal() if book.available_copies > 0
        ]

    def list_books_by_author(self, author: str) -> list[Book]:
        """Return all books by an author using the author index and AVL tree."""
        return self.search_by_author(author)

    def list_borrowed_books(self, member_id: str) -> list[Book]:
        """Return Book objects currently borrowed by the given member."""
        member = self.get_member(member_id)
        if member is None:
            raise MemberNotFoundError(f"Member '{member_id}' was not found.")

        borrowed: list[Book] = []
        for isbn in member.borrowed_books:
            book = self.books.search(isbn)
            if book is not None:
                borrowed.append(book)
        return borrowed

    def load_books_from_csv(self, csv_path: str | Path) -> tuple[int, list[str]]:
        """Load books from a CSV file using add_book so all indexes stay synchronized.

        Expected columns: ISBN,Title,Author,Year,Category,TotalCopies
        Returns (loaded_count, error_messages).
        """
        path = Path(csv_path)
        loaded_count = 0
        errors: list[str] = []

        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            required_columns = {
                "ISBN",
                "Title",
                "Author",
                "Year",
                "Category",
                "TotalCopies",
            }
            if reader.fieldnames is None or not required_columns.issubset(
                set(reader.fieldnames)
            ):
                raise ValidationError(
                    "CSV must contain headers: ISBN,Title,Author,Year,Category,TotalCopies"
                )

            for row_num, row in enumerate(reader, start=2):
                try:
                    year = int((row.get("Year") or "").strip())
                    total_copies = int((row.get("TotalCopies") or "").strip())
                    book = Book(
                        isbn=(row.get("ISBN") or "").strip(),
                        title=(row.get("Title") or "").strip(),
                        author=(row.get("Author") or "").strip(),
                        year=year,
                        category=(row.get("Category") or "").strip(),
                        total_copies=total_copies,
                    )
                    self.add_book(book)
                    loaded_count += 1
                except Exception as exc:
                    errors.append(f"Row {row_num}: {exc}")

        return loaded_count, errors
