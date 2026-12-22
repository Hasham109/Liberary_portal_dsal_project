"""Simple SQLite persistence helper for the UET Library Management System.

SQLite is used strictly for durable storage across restarts and optional loan/activity
history. All required searches (ISBN, title, author, member ID) still run through the
in-memory custom AVL tree and hash tables in LibrarySystem.
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3

from app.library_system import LibrarySystem
from app.models import Book, Member


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection with foreign-key enforcement enabled."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection


def init_db(db_path: str | Path) -> None:
    """Create database tables if they do not already exist."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                isbn TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                year INTEGER NOT NULL,
                category TEXT NOT NULL,
                total_copies INTEGER NOT NULL,
                available_copies INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS members (
                member_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                member_type TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS loans (
                loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id TEXT NOT NULL,
                isbn TEXT NOT NULL,
                borrowed_at TEXT NOT NULL,
                due_at TEXT NOT NULL,
                returned_at TEXT,
                FOREIGN KEY (member_id) REFERENCES members(member_id),
                FOREIGN KEY (isbn) REFERENCES books(isbn)
            );

            CREATE TABLE IF NOT EXISTS activity_logs (
                activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_type TEXT NOT NULL,
                description TEXT NOT NULL,
                member_id TEXT,
                isbn TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )


def is_initial_seeded(db_path: str | Path) -> bool:
    """Return True if the database has already been seeded once."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT value FROM app_meta WHERE key = 'initial_seeded'"
        ).fetchone()
        return row is not None and row["value"] == "1"


def mark_initial_seeded(db_path: str | Path) -> None:
    """Record that initial sample data has been seeded into this database."""
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('initial_seeded', '1')"
        )


def load_library_from_db(db_path: str | Path) -> LibrarySystem:
    """Load all persisted books, members, and active loans into a fresh LibrarySystem."""
    init_db(db_path)
    library = LibrarySystem()

    with get_connection(db_path) as conn:
        book_rows = conn.execute(
            "SELECT isbn, title, author, year, category, total_copies, available_copies "
            "FROM books ORDER BY isbn"
        ).fetchall()
        for row in book_rows:
            library.add_book(
                Book(
                    isbn=row["isbn"],
                    title=row["title"],
                    author=row["author"],
                    year=row["year"],
                    category=row["category"],
                    total_copies=row["total_copies"],
                    available_copies=row["available_copies"],
                )
            )

        active_loans_by_member: dict[str, list[str]] = {}
        loan_rows = conn.execute(
            "SELECT member_id, isbn FROM loans WHERE returned_at IS NULL ORDER BY loan_id"
        ).fetchall()
        for row in loan_rows:
            active_loans_by_member.setdefault(row["member_id"], []).append(row["isbn"])

        member_rows = conn.execute(
            "SELECT member_id, name, member_type FROM members ORDER BY member_id"
        ).fetchall()
        for row in member_rows:
            member_id = row["member_id"]
            library.add_member(
                Member(
                    member_id=member_id,
                    name=row["name"],
                    member_type=row["member_type"],
                    borrowed_books=list(active_loans_by_member.get(member_id, [])),
                )
            )

    return library


def _log_activity(
    conn: sqlite3.Connection,
    action_type: str,
    description: str,
    member_id: str | None = None,
    isbn: str | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO activity_logs (action_type, description, member_id, isbn, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (action_type, description, member_id, isbn, _utc_now_iso()),
    )


def save_book_db(db_path: str | Path, book: Book) -> None:
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO books (
                isbn, title, author, year, category,
                total_copies, available_copies, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                book.isbn,
                book.title,
                book.author,
                book.year,
                book.category,
                book.total_copies,
                book.available_copies,
                now,
                now,
            ),
        )
        _log_activity(
            conn,
            "BOOK_ADDED",
            f"Added '{book.title}' ({book.total_copies} copies)",
            isbn=book.isbn,
        )


def update_book_db(db_path: str | Path, book: Book) -> None:
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE books
            SET title = ?, author = ?, year = ?, category = ?,
                total_copies = ?, available_copies = ?, updated_at = ?
            WHERE isbn = ?
            """,
            (
                book.title,
                book.author,
                book.year,
                book.category,
                book.total_copies,
                book.available_copies,
                now,
                book.isbn,
            ),
        )
        _log_activity(
            conn,
            "BOOK_UPDATED",
            f"Updated '{book.title}'",
            isbn=book.isbn,
        )


def delete_book_db(db_path: str | Path, book: Book) -> None:
    with get_connection(db_path) as conn:
        # Remove any historical returned loans for this ISBN before deleting the book row.
        conn.execute(
            "DELETE FROM loans WHERE isbn = ? AND returned_at IS NOT NULL",
            (book.isbn,),
        )
        conn.execute("DELETE FROM books WHERE isbn = ?", (book.isbn,))
        _log_activity(
            conn,
            "BOOK_REMOVED",
            f"Removed '{book.title}'",
            isbn=book.isbn,
        )


def save_member_db(db_path: str | Path, member: Member) -> None:
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO members (member_id, name, member_type, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (member.member_id, member.name, member.member_type, now, now),
        )
        _log_activity(
            conn,
            "MEMBER_REGISTERED",
            f"Registered member '{member.name}' ({member.member_id})",
            member_id=member.member_id,
        )


def update_member_db(db_path: str | Path, member: Member) -> None:
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE members
            SET name = ?, member_type = ?, updated_at = ?
            WHERE member_id = ?
            """,
            (member.name, member.member_type, now, member.member_id),
        )
        _log_activity(
            conn,
            "MEMBER_UPDATED",
            f"Updated member '{member.name}' ({member.member_id})",
            member_id=member.member_id,
        )


def delete_member_db(db_path: str | Path, member: Member) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            "DELETE FROM loans WHERE member_id = ? AND returned_at IS NOT NULL",
            (member.member_id,),
        )
        conn.execute("DELETE FROM members WHERE member_id = ?", (member.member_id,))
        _log_activity(
            conn,
            "MEMBER_REMOVED",
            f"Removed member '{member.name}' ({member.member_id})",
            member_id=member.member_id,
        )


def record_borrow_db(
    db_path: str | Path,
    member: Member,
    book: Book,
    loan_days: int = 14,
) -> None:
    now_dt = datetime.now(timezone.utc)
    borrowed_at = now_dt.isoformat()
    due_at = (now_dt + timedelta(days=loan_days)).isoformat()

    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE books
            SET available_copies = ?, updated_at = ?
            WHERE isbn = ?
            """,
            (book.available_copies, borrowed_at, book.isbn),
        )
        conn.execute(
            """
            INSERT INTO loans (member_id, isbn, borrowed_at, due_at, returned_at)
            VALUES (?, ?, ?, ?, NULL)
            """,
            (member.member_id, book.isbn, borrowed_at, due_at),
        )
        _log_activity(
            conn,
            "BOOK_BORROWED",
            f"{member.member_id} borrowed '{book.title}'",
            member_id=member.member_id,
            isbn=book.isbn,
        )


def record_return_db(db_path: str | Path, member: Member, book: Book) -> None:
    returned_at = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE books
            SET available_copies = ?, updated_at = ?
            WHERE isbn = ?
            """,
            (book.available_copies, returned_at, book.isbn),
        )
        conn.execute(
            """
            UPDATE loans
            SET returned_at = ?
            WHERE loan_id = (
                SELECT loan_id FROM loans
                WHERE member_id = ? AND isbn = ? AND returned_at IS NULL
                ORDER BY loan_id ASC
                LIMIT 1
            )
            """,
            (returned_at, member.member_id, book.isbn),
        )
        _log_activity(
            conn,
            "BOOK_RETURNED",
            f"{member.member_id} returned '{book.title}'",
            member_id=member.member_id,
            isbn=book.isbn,
        )


def get_all_members_db(db_path: str | Path) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT member_id, name, member_type FROM members ORDER BY member_id"
        ).fetchall()
        return [dict(r) for r in rows]


def get_member_loans_db(db_path: str | Path, member_id: str) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT l.loan_id, l.member_id, l.isbn, b.title,
                   l.borrowed_at, l.due_at, l.returned_at
            FROM loans l
            JOIN books b ON b.isbn = l.isbn
            WHERE l.member_id = ?
            ORDER BY l.loan_id DESC
            """,
            (member_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_active_loans_db(db_path: str | Path) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT l.loan_id, l.member_id, m.name AS member_name,
                   l.isbn, b.title AS book_title,
                   l.borrowed_at, l.due_at
            FROM loans l
            JOIN members m ON m.member_id = l.member_id
            JOIN books b ON b.isbn = l.isbn
            WHERE l.returned_at IS NULL
            ORDER BY l.due_at ASC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def get_overdue_loans_db(db_path: str | Path) -> list[dict]:
    now_iso = _utc_now_iso()
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT l.loan_id, l.member_id, m.name AS member_name,
                   l.isbn, b.title AS book_title,
                   l.borrowed_at, l.due_at
            FROM loans l
            JOIN members m ON m.member_id = l.member_id
            JOIN books b ON b.isbn = l.isbn
            WHERE l.returned_at IS NULL AND l.due_at < ?
            ORDER BY l.due_at ASC
            """,
            (now_iso,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_recent_activity_db(db_path: str | Path, limit: int = 10) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT activity_id, action_type, description, member_id, isbn, created_at
            FROM activity_logs
            ORDER BY activity_id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def seed_sample_data_db(
    db_path: str | Path,
    library: LibrarySystem,
    csv_path: str | Path,
) -> tuple[int, int]:
    """Idempotently seed 50 sample books and 20 sample members if not yet present."""
    books_added = 0
    members_added = 0
    path = Path(csv_path)

    if path.exists():
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                isbn = (row.get("ISBN") or "").strip()
                if library.search_by_isbn(isbn) is not None:
                    continue
                book = Book(
                    isbn=isbn,
                    title=(row.get("Title") or "").strip(),
                    author=(row.get("Author") or "").strip(),
                    year=int((row.get("Year") or "").strip()),
                    category=(row.get("Category") or "").strip(),
                    total_copies=int((row.get("TotalCopies") or "").strip()),
                )
                library.add_book(book)
                save_book_db(db_path, book)
                books_added += 1

    for i in range(1, 21):
        member_id = f"2025-EE-{i:03d}"
        if library.get_member(member_id) is not None:
            continue
        member = Member(member_id=member_id, name=f"Student {i}", member_type="student")
        library.add_member(member)
        save_member_db(db_path, member)
        members_added += 1

    return books_added, members_added
