"""Central LibrarySystem service coordinating AVL tree, hash tables, and linked lists."""

from __future__ import annotations

from app.dsa.avl_tree import AVLTree
from app.dsa.hash_table import HashTable
from app.dsa.linked_list import ISBNLinkedList
from app.dsa.normalization import normalize_text
from app.models import (
    MAX_BOOKS,
    MAX_BORROWED_PER_MEMBER,
    MAX_MEMBERS,
    Book,
    BookCurrentlyBorrowedError,
    BookNotBorrowedError,
    BookNotFoundError,
    BookUnavailableError,
    BorrowLimitExceededError,
    DuplicateBorrowError,
    DuplicateISBNError,
    DuplicateMemberError,
    DuplicateTitleError,
    CapacityExceededError,
    LibraryError,
    Member,
    MemberNotFoundError,
    ValidationError,
)


class LibrarySystem:
    """Coordinates the AVL book catalogue, title/author indexes, and member database."""

    def __init__(self) -> None:
        self.books: AVLTree = AVLTree()
        self.title_index: HashTable = HashTable()
        self.author_index: HashTable = HashTable()
        self.members: HashTable = HashTable()

    def add_book(self, book: Book) -> None:
        """Add a Book to the AVL tree and synchronize title and author indexes.

        Inputs:
            book: Validated Book instance.
        Returns:
            None. Raises CapacityExceededError, DuplicateISBNError, or DuplicateTitleError.
        Steps:
            1. Check the 200-book capacity and reject duplicate ISBNs.
            2. Normalize title and author; enforce the unique-title policy.
            3. Insert Book into AVLTree, normalized title -> ISBN into title_index,
               and ISBN into author_index[normalized_author].
            4. Roll back earlier index changes if a later step fails.
        Time Complexity:
            O(log n) average case (AVL insert + O(1) average hash inserts).
        """
        if not isinstance(book, Book):
            raise ValidationError("Expected a Book instance.")

        if len(self.books) >= MAX_BOOKS:
            raise CapacityExceededError(
                f"Book catalogue capacity of {MAX_BOOKS} reached."
            )

        if self.books.search(book.isbn) is not None:
            raise DuplicateISBNError(f"Book with ISBN '{book.isbn}' already exists.")

        norm_title = normalize_text(book.title)
        norm_author = normalize_text(book.author)

        if self.title_index.contains(norm_title):
            raise DuplicateTitleError(
                f"A book with title '{book.title}' already exists."
            )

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

    def update_book(
        self,
        isbn: str,
        *,
        title: str | None = None,
        author: str | None = None,
        year: int | None = None,
        category: str | None = None,
        total_copies: int | None = None,
    ) -> Book:
        """Update an existing book's metadata and keep title/author indexes synchronized.

        Inputs:
            isbn: Immutable 13-digit ISBN of the book to update.
            title, author, year, category, total_copies: Optional updated fields.
        Returns:
            The updated Book object stored in the AVL tree.
        Steps:
            1. Locate the Book in the AVL tree.
            2. Validate all new field values and ensure total_copies >= borrowed_count.
            3. Check title uniqueness if the normalized title changed.
            4. Update title_index and author_index if title or author changed.
        Time Complexity:
            O(log n) average case (AVL lookup + O(1) average hash updates).
        """
        book = self.search_by_isbn(isbn)
        if book is None:
            raise BookNotFoundError(f"Book with ISBN '{isbn}' was not found.")

        borrowed_count = book.total_copies - book.available_copies
        new_title = book.title if title is None else title
        new_author = book.author if author is None else author
        new_year = book.year if year is None else year
        new_category = book.category if category is None else category
        new_total = book.total_copies if total_copies is None else total_copies

        if not isinstance(new_total, int) or isinstance(new_total, bool):
            raise ValidationError("Total copies must be an integer.")
        if new_total < borrowed_count:
            raise ValidationError(
                f"Cannot reduce total copies to {new_total}: {borrowed_count} copy/copies are currently borrowed."
            )

        new_available = new_total - borrowed_count
        # Validate all fields via Book constructor before mutating indexes.
        validated_book = Book(
            isbn=book.isbn,
            title=new_title,
            author=new_author,
            year=new_year,
            category=new_category,
            total_copies=new_total,
            available_copies=new_available,
        )

        old_norm_title = normalize_text(book.title)
        new_norm_title = normalize_text(validated_book.title)
        if new_norm_title != old_norm_title and self.title_index.contains(new_norm_title):
            raise DuplicateTitleError(
                f"A book with title '{validated_book.title}' already exists."
            )

        old_norm_author = normalize_text(book.author)
        new_norm_author = normalize_text(validated_book.author)

        if new_norm_title != old_norm_title:
            self.title_index.delete(old_norm_title)
            self.title_index.insert(new_norm_title, book.isbn)

        if new_norm_author != old_norm_author:
            old_list = self.author_index.search(old_norm_author)
            if old_list is not None:
                old_list.remove(book.isbn)
                if old_list.is_empty():
                    self.author_index.delete(old_norm_author)

            new_list = self.author_index.search(new_norm_author)
            if new_list is None:
                new_list = ISBNLinkedList()
                new_list.append(book.isbn)
                self.author_index.insert(new_norm_author, new_list)
            else:
                new_list.append(book.isbn)

        book.title = validated_book.title
        book.author = validated_book.author
        book.year = validated_book.year
        book.category = validated_book.category
        book.total_copies = validated_book.total_copies
        book.available_copies = validated_book.available_copies
        return book

    def remove_book(self, isbn: str) -> Book:
        """Remove an unborrowed book from the AVL tree and both book indexes.

        Inputs:
            isbn: 13-digit ISBN string of the book to remove.
        Returns:
            The removed Book object.
        Steps:
            1. Locate the book in the AVL tree; reject if missing.
            2. Reject if any copies are currently borrowed.
            3. Delete from AVL tree, title_index, and author_index (removing the
               author key if its ISBN list becomes empty).
        Time Complexity:
            O(log n) average case (AVL deletion dominates).
        """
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

    def add_member(self, member: Member) -> None:
        """Register a new Member in the member hash table.

        Inputs:
            member: Validated Member instance.
        Returns:
            None. Raises CapacityExceededError or DuplicateMemberError.
        Steps:
            1. Check the 50-member capacity.
            2. Reject duplicate member IDs.
            3. Insert member_id -> Member into self.members.
        Time Complexity:
            O(1) average case.
        """
        if not isinstance(member, Member):
            raise ValidationError("Expected a Member instance.")

        if len(self.members) >= MAX_MEMBERS:
            raise CapacityExceededError(
                f"Member database capacity of {MAX_MEMBERS} reached."
            )

        if self.members.contains(member.member_id):
            raise DuplicateMemberError(
                f"Member with ID '{member.member_id}' already exists."
            )

        if len(member.borrowed_books) > MAX_BORROWED_PER_MEMBER:
            raise BorrowLimitExceededError(
                f"Member cannot start with more than {MAX_BORROWED_PER_MEMBER} borrowed books."
            )

        self.members.insert(member.member_id, member)

    def get_member(self, member_id: str) -> Member | None:
        """Look up a Member by member_id using the member hash table.

        Inputs:
            member_id: Member identifier string (e.g., '2025-EE-064').
        Returns:
            The Member object if found, or None if absent.
        Steps:
            1. Search self.members using trimmed member_id.
        Time Complexity:
            O(1) average case.
        """
        if not isinstance(member_id, str):
            raise ValidationError("Member ID must be a string.")
        return self.members.search(member_id.strip())

    def remove_member(self, member_id: str) -> Member:
        """Remove a member only if they have no active borrowed books.

        Inputs:
            member_id: Member identifier string.
        Returns:
            The removed Member object.
        Steps:
            1. Look up member in self.members.
            2. Reject if member has active borrowed books.
            3. Delete from self.members.
        Time Complexity:
            O(1) average case.
        """
        member = self.get_member(member_id)
        if member is None:
            raise MemberNotFoundError(f"Member '{member_id}' was not found.")
        if member.borrowed_books:
            raise LibraryError(
                f"Cannot remove member '{member.member_id}' while they have borrowed books."
            )
        removed = self.members.delete(member.member_id)
        assert removed is not None
        return removed

    def search_by_isbn(self, isbn: str) -> Book | None:
        """Search for a Book directly in the AVL tree by ISBN.

        Inputs:
            isbn: 13-digit ISBN string.
        Returns:
            The matching Book object, or None if not found.
        Steps:
            1. Query self.books.search(isbn.strip()).
        Time Complexity:
            O(log n) worst and average case.
        """
        if not isinstance(isbn, str):
            raise ValidationError("ISBN must be a string.")
        return self.books.search(isbn.strip())

    def search_by_title(self, title: str) -> Book | None:
        """Search for a Book by exact normalized title.

        Inputs:
            title: Book title string.
        Returns:
            The matching Book object, or None if not found.
        Steps:
            1. Normalize title.
            2. Look up ISBN in self.title_index (O(1) average).
            3. Look up full Book object in self.books AVL tree (O(log n)).
        Time Complexity:
            O(log n) average overall.
        """
        norm_title = normalize_text(title)
        if not norm_title:
            return None
        isbn = self.title_index.search(norm_title)
        if isbn is None:
            return None
        return self.books.search(isbn)

    def search_by_author(self, author: str) -> list[Book]:
        """Search for all Books by exact normalized author name.

        Inputs:
            author: Author name string.
        Returns:
            List of matching Book objects (empty list if none).
        Steps:
            1. Normalize author name.
            2. Look up ISBNLinkedList in self.author_index (O(1) average).
            3. Traverse the linked list and look up each ISBN in self.books (O(log n) each).
        Time Complexity:
            O(1 + k log n) average, where k is the number of books by the author.
        """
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
        """Borrow one copy of a book for a member after validating all rules.

        Inputs:
            member_id: Registered member ID.
            isbn: 13-digit ISBN of the book to borrow.
        Returns:
            None. Raises domain errors without mutating state if any check fails.
        Steps:
            1. Look up member in self.members and book in self.books.
            2. Verify available_copies > 0, member has < 5 borrowed books, and
               the member has not already borrowed this ISBN.
            3. Decrement book.available_copies and append isbn to member.borrowed_books.
        Time Complexity:
            O(log n) average (dominated by AVL lookup; member list has <= 5 items).
        """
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

        if len(member.borrowed_books) >= MAX_BORROWED_PER_MEMBER:
            raise BorrowLimitExceededError(
                f"Member '{member.member_id}' has already reached the limit of "
                f"{MAX_BORROWED_PER_MEMBER} borrowed books."
            )

        if book.isbn in member.borrowed_books:
            raise DuplicateBorrowError(
                f"Member '{member.member_id}' has already borrowed ISBN '{book.isbn}'."
            )

        book.available_copies -= 1
        member.borrowed_books.append(book.isbn)

    def return_book(self, member_id: str, isbn: str) -> None:
        """Return a borrowed book and restore copy availability.

        Inputs:
            member_id: Registered member ID.
            isbn: 13-digit ISBN of the book being returned.
        Returns:
            None. Raises domain errors without mutating state if any check fails.
        Steps:
            1. Look up member in self.members and book in self.books.
            2. Verify isbn is in member.borrowed_books and available < total copies.
            3. Remove isbn from member.borrowed_books and increment available_copies.
        Time Complexity:
            O(log n) average (dominated by AVL lookup; member list has <= 5 items).
        """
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
