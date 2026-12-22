"""Menu-driven CLI for the UET Library Management System."""

from __future__ import annotations

from pathlib import Path

from library_system import LibrarySystem
from models import Book, LibraryError, Member


DEFAULT_CSV_PATH = Path(__file__).resolve().parent / "data" / "books.csv"


def _prompt_non_empty(prompt: str) -> str:
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Input cannot be empty. Please try again.")


def _prompt_int(prompt: str) -> int:
    while True:
        raw = input(prompt).strip()
        try:
            return int(raw)
        except ValueError:
            print("Invalid integer. Please enter a valid whole number.")


def _print_book(book: Book) -> None:
    print(
        f"  ISBN: {book.isbn} | Title: {book.title} | Author: {book.author} | "
        f"Year: {book.year} | Category: {book.category} | "
        f"Available: {book.available_copies}/{book.total_copies}"
    )


def _handle_add_book(library: LibrarySystem) -> None:
    isbn = _prompt_non_empty("Enter 13-digit ISBN: ")
    title = _prompt_non_empty("Enter title: ")
    author = _prompt_non_empty("Enter author: ")
    year = _prompt_int("Enter publication year: ")
    category = _prompt_non_empty("Enter category: ")
    total_copies = _prompt_int("Enter total copies: ")

    book = Book(
        isbn=isbn,
        title=title,
        author=author,
        year=year,
        category=category,
        total_copies=total_copies,
    )
    library.add_book(book)
    print(f"Book '{book.title}' (ISBN {book.isbn}) added successfully.")


def _handle_add_member(library: LibrarySystem) -> None:
    member_id = _prompt_non_empty("Enter member ID (e.g., 2025-EE-064): ")
    name = _prompt_non_empty("Enter member name: ")
    member_type = input("Enter member type [student]: ").strip() or "student"

    member = Member(member_id=member_id, name=name, member_type=member_type)
    library.add_member(member)
    print(f"Member '{member.name}' ({member.member_id}) registered successfully.")


def _handle_search_isbn(library: LibrarySystem) -> None:
    isbn = _prompt_non_empty("Enter 13-digit ISBN to search: ")
    book = library.search_by_isbn(isbn)
    if book is None:
        print(f"No book found with ISBN '{isbn}'.")
    else:
        print("Book found:")
        _print_book(book)


def _handle_search_title(library: LibrarySystem) -> None:
    title = _prompt_non_empty("Enter exact book title to search: ")
    book = library.search_by_title(title)
    if book is None:
        print(f"No book found with title '{title}'.")
    else:
        print("Book found:")
        _print_book(book)


def _handle_search_author(library: LibrarySystem) -> None:
    author = _prompt_non_empty("Enter exact author name to search: ")
    books = library.search_by_author(author)
    if not books:
        print(f"No books found for author '{author}'.")
    else:
        print(f"Found {len(books)} book(s) by '{author}':")
        for book in books:
            _print_book(book)


def _handle_borrow_book(library: LibrarySystem) -> None:
    member_id = _prompt_non_empty("Enter member ID: ")
    isbn = _prompt_non_empty("Enter 13-digit ISBN to borrow: ")
    library.borrow_book(member_id, isbn)
    print(f"Book {isbn} borrowed successfully by member {member_id}.")


def _handle_return_book(library: LibrarySystem) -> None:
    member_id = _prompt_non_empty("Enter member ID: ")
    isbn = _prompt_non_empty("Enter 13-digit ISBN to return: ")
    library.return_book(member_id, isbn)
    print(f"Book {isbn} returned successfully by member {member_id}.")


def _handle_list_all_books(library: LibrarySystem) -> None:
    books = library.list_all_books()
    if not books:
        print("The library catalogue is empty.")
        return
    print(f"All books sorted by ISBN ({len(books)} total):")
    for book in books:
        _print_book(book)


def _handle_list_available_books(library: LibrarySystem) -> None:
    books = library.list_available_books()
    if not books:
        print("No books are currently available.")
        return
    print(f"Available books ({len(books)} total):")
    for book in books:
        _print_book(book)


def _handle_list_borrowed_books(library: LibrarySystem) -> None:
    member_id = _prompt_non_empty("Enter member ID: ")
    books = library.list_borrowed_books(member_id)
    if not books:
        print(f"Member '{member_id}' currently has no borrowed books.")
        return
    print(f"Books borrowed by '{member_id}' ({len(books)}):")
    for book in books:
        _print_book(book)


def _handle_remove_book(library: LibrarySystem) -> None:
    isbn = _prompt_non_empty("Enter 13-digit ISBN to remove: ")
    removed = library.remove_book(isbn)
    print(f"Removed book '{removed.title}' (ISBN {removed.isbn}).")


def _handle_load_sample_data(library: LibrarySystem) -> None:
    if DEFAULT_CSV_PATH.exists():
        loaded_books, errors = library.load_books_from_csv(DEFAULT_CSV_PATH)
        print(f"Loaded {loaded_books} books from {DEFAULT_CSV_PATH.name}.")
        for err in errors:
            print(f"  Warning: {err}")
    else:
        print(f"Sample CSV not found at {DEFAULT_CSV_PATH}.")

    added_members = 0
    for i in range(1, 21):
        member_id = f"2025-EE-{i:03d}"
        if library.get_member(member_id) is None:
            library.add_member(Member(member_id=member_id, name=f"Student {i}"))
            added_members += 1
    print(f"Added {added_members} sample members.")


def print_menu() -> None:
    print("\n========== UET LIBRARY MANAGEMENT SYSTEM ==========")
    print("1. Add book")
    print("2. Add member")
    print("3. Search book by ISBN")
    print("4. Search book by title")
    print("5. Search books by author")
    print("6. Borrow book")
    print("7. Return book")
    print("8. List all books")
    print("9. List available books")
    print("10. List member's borrowed books")
    print("11. Remove book")
    print("12. Load sample data (50 books & 20 members)")
    print("0. Exit")


def main() -> None:
    library = LibrarySystem()
    handlers = {
        "1": _handle_add_book,
        "2": _handle_add_member,
        "3": _handle_search_isbn,
        "4": _handle_search_title,
        "5": _handle_search_author,
        "6": _handle_borrow_book,
        "7": _handle_return_book,
        "8": _handle_list_all_books,
        "9": _handle_list_available_books,
        "10": _handle_list_borrowed_books,
        "11": _handle_remove_book,
        "12": _handle_load_sample_data,
    }

    while True:
        print_menu()
        choice = input("Select an option (0-12): ").strip()

        if choice == "0":
            print("Goodbye!")
            break

        handler = handlers.get(choice)
        if handler is None:
            print("Invalid menu choice. Please enter a number from 0 to 12.")
            continue

        try:
            handler(library)
        except (LibraryError, ValueError, TypeError) as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    main()
