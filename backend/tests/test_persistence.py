"""Persistence tests verifying SQLite save/load and in-memory DSA index rebuilding."""

from __future__ import annotations

from pathlib import Path

from app.database import (
    load_library_from_db,
    record_borrow_db,
    record_return_db,
    save_book_db,
    save_member_db,
    seed_sample_data_db,
)
from app.library_system import LibrarySystem
from app.models import Book, Member


def test_records_survive_restart_and_rebuild_all_dsa_indexes(tmp_path: Path) -> None:
    db_file = tmp_path / "library.db"
    lib1 = load_library_from_db(db_file)

    book = Book(
        isbn="9780132350884",
        title="Clean Code",
        author="Robert Martin",
        year=2008,
        category="Programming",
        total_copies=3,
    )
    member = Member(member_id="2025-EE-064", name="Hamza")

    lib1.add_book(book)
    save_book_db(db_file, book)

    lib1.add_member(member)
    save_member_db(db_file, member)

    lib1.borrow_book(member.member_id, book.isbn)
    record_borrow_db(db_file, member, book)

    # Simulate server restart by loading a brand-new LibrarySystem from SQLite
    lib2 = load_library_from_db(db_file)
    assert len(lib2.books) == 1
    assert len(lib2.members) == 1

    reloaded_book = lib2.search_by_title("  clean   code ")
    assert reloaded_book is not None
    assert reloaded_book.available_copies == 2
    assert lib2.search_by_author("robert martin") == [reloaded_book]

    reloaded_member = lib2.get_member("2025-EE-064")
    assert reloaded_member is not None
    assert reloaded_member.borrowed_books == ["9780132350884"]

    # Return book and verify persistence again
    lib2.return_book(reloaded_member.member_id, reloaded_book.isbn)
    record_return_db(db_file, reloaded_member, reloaded_book)

    lib3 = load_library_from_db(db_file)
    assert lib3.search_by_isbn("9780132350884").available_copies == 3  # type: ignore[union-attr]
    assert lib3.get_member("2025-EE-064").borrowed_books == []  # type: ignore[union-attr]


def test_idempotent_seed_50_books_and_20_members(tmp_path: Path) -> None:
    db_file = tmp_path / "seed.db"
    csv_path = Path(__file__).resolve().parent.parent / "data" / "books.csv"

    lib = load_library_from_db(db_file)
    books_added, members_added = seed_sample_data_db(db_file, lib, csv_path)
    assert books_added == 50
    assert members_added == 20

    # Calling seed a second time must not duplicate records
    books_added_2, members_added_2 = seed_sample_data_db(db_file, lib, csv_path)
    assert books_added_2 == 0
    assert members_added_2 == 0
    assert len(lib.books) == 50
    assert len(lib.members) == 20


def test_vercel_cold_start_auto_seeds_empty_db(tmp_path: Path, monkeypatch) -> None:
    from app.database import delete_book_db
    from app.main import create_app

    db_file = tmp_path / "vercel_cold.db"
    monkeypatch.setenv("VERCEL", "1")
    app = create_app(db_path=db_file)
    assert len(app.state.library.books) == 50
    assert len(app.state.library.members) == 20

    # Removing all books must persist; reloading must NOT re-add dummy data.
    for book in app.state.library.list_all_books():
        removed = app.state.library.remove_book(book.isbn)
        delete_book_db(db_file, removed)

    reloaded_app = create_app(db_path=db_file)
    assert len(reloaded_app.state.library.books) == 0
