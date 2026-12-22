"""FastAPI routes for the UET Library Management System.

Routes validate HTTP input with Pydantic, delegate directly to LibrarySystem
(in-memory DSA), and persist changes to SQLite via database.py.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from app.database import (
    delete_book_db,
    delete_member_db,
    get_active_loans_db,
    get_all_members_db,
    get_member_loans_db,
    get_overdue_loans_db,
    get_recent_activity_db,
    load_library_from_db,
    record_borrow_db,
    record_return_db,
    save_book_db,
    save_member_db,
    seed_sample_data_db,
    update_book_db,
    update_member_db,
)
from app.library_system import LibrarySystem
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
    CapacityExceededError,
    DuplicateBorrowError,
    DuplicateISBNError,
    DuplicateMemberError,
    DuplicateTitleError,
    LibraryError,
    Member,
    MemberNotFoundError,
    ValidationError,
)


router = APIRouter(prefix="/api")

DEFAULT_CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "books.csv"


class BookCreateRequest(BaseModel):
    isbn: str = Field(..., min_length=13, max_length=13)
    title: str = Field(..., min_length=1)
    author: str = Field(..., min_length=1)
    year: int
    category: str = Field(..., min_length=1)
    total_copies: int = Field(..., gt=0)


class BookUpdateRequest(BaseModel):
    title: str | None = None
    author: str | None = None
    year: int | None = None
    category: str | None = None
    total_copies: int | None = Field(default=None, gt=0)


class BookResponse(BaseModel):
    isbn: str
    title: str
    author: str
    year: int
    category: str
    total_copies: int
    available_copies: int


class MemberCreateRequest(BaseModel):
    member_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    member_type: str = Field(default="student", min_length=1)


class MemberUpdateRequest(BaseModel):
    name: str | None = None
    member_type: str | None = None


class MemberResponse(BaseModel):
    member_id: str
    name: str
    member_type: str
    borrowed_books: list[str]
    borrowed_count: int


class CirculationRequest(BaseModel):
    member_id: str = Field(..., min_length=1)
    isbn: str = Field(..., min_length=13, max_length=13)


def _book_to_response(book: Book) -> BookResponse:
    return BookResponse(
        isbn=book.isbn,
        title=book.title,
        author=book.author,
        year=book.year,
        category=book.category,
        total_copies=book.total_copies,
        available_copies=book.available_copies or 0,
    )


def _member_to_response(member: Member) -> MemberResponse:
    return MemberResponse(
        member_id=member.member_id,
        name=member.name,
        member_type=member.member_type,
        borrowed_books=list(member.borrowed_books),
        borrowed_count=len(member.borrowed_books),
    )


def _raise_http_error(exc: LibraryError) -> None:
    if isinstance(exc, (BookNotFoundError, MemberNotFoundError)):
        status_code = 404
        code = "NOT_FOUND"
    elif isinstance(
        exc,
        (
            DuplicateISBNError,
            DuplicateTitleError,
            DuplicateMemberError,
            DuplicateBorrowError,
            BookCurrentlyBorrowedError,
            BookUnavailableError,
            BorrowLimitExceededError,
            CapacityExceededError,
        ),
    ):
        status_code = 409
        code = type(exc).__name__.upper()
    elif isinstance(exc, (ValidationError, BookNotBorrowedError)):
        status_code = 400
        code = type(exc).__name__.upper()
    else:
        status_code = 400
        code = "LIBRARY_ERROR"

    raise HTTPException(
        status_code=status_code,
        detail={"code": code, "message": str(exc)},
    )


def _get_state(request: Request) -> tuple[LibrarySystem, str]:
    return request.app.state.library, request.app.state.db_path


def _rebuild_from_db(request: Request) -> None:
    request.app.state.library = load_library_from_db(request.app.state.db_path)


@router.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok", "service": "UET Library Management System"}


@router.get("/dashboard/summary")
def dashboard_summary(request: Request) -> dict[str, Any]:
    """Return live library metrics derived from the in-memory AVL and member structures."""
    library, db_path = _get_state(request)
    all_books = library.list_all_books()
    low_stock_threshold = int(os.getenv("LOW_STOCK_THRESHOLD", "2"))

    total_copies = sum(b.total_copies for b in all_books)
    available_copies = sum((b.available_copies or 0) for b in all_books)
    borrowed_copies = total_copies - available_copies
    low_stock_books = [
        _book_to_response(b).model_dump()
        for b in all_books
        if 0 < (b.available_copies or 0) <= low_stock_threshold
    ]
    out_of_stock_books = [
        _book_to_response(b).model_dump()
        for b in all_books
        if (b.available_copies or 0) == 0
    ]

    category_counts: dict[str, int] = {}
    for book in all_books:
        category_counts[book.category] = category_counts.get(book.category, 0) + 1

    return {
        "unique_books": len(library.books),
        "max_books": MAX_BOOKS,
        "total_copies": total_copies,
        "available_copies": available_copies,
        "borrowed_copies": borrowed_copies,
        "registered_members": len(library.members),
        "max_members": MAX_MEMBERS,
        "low_stock_threshold": low_stock_threshold,
        "low_stock_count": len(low_stock_books),
        "out_of_stock_count": len(out_of_stock_books),
        "low_stock_books": low_stock_books,
        "out_of_stock_books": out_of_stock_books,
        "category_distribution": [
            {"category": k, "count": v} for k, v in sorted(category_counts.items())
        ],
        "active_loans_count": len(get_active_loans_db(db_path)),
    }


@router.get("/dashboard/recent-activity")
def recent_activity(
    request: Request, limit: int = Query(default=10, ge=1, le=50)
) -> list[dict]:
    """Return recent circulation and catalogue activity events."""
    _, db_path = _get_state(request)
    return get_recent_activity_db(db_path, limit=limit)


@router.get("/books")
def list_books(
    request: Request,
    category: str | None = None,
    availability: str | None = Query(default=None, pattern="^(available|out_of_stock)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
) -> dict[str, Any]:
    """List books sorted by ISBN (via AVL inorder traversal) with optional filtering."""
    library, _ = _get_state(request)
    books = library.list_all_books()

    if category:
        cat_lower = category.strip().lower()
        books = [b for b in books if b.category.lower() == cat_lower]
    if availability == "available":
        books = [b for b in books if (b.available_copies or 0) > 0]
    elif availability == "out_of_stock":
        books = [b for b in books if (b.available_copies or 0) == 0]

    total = len(books)
    start = (page - 1) * page_size
    end = start + page_size
    items = [_book_to_response(b).model_dump() for b in books[start:end]]

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/books", response_model=BookResponse, status_code=201)
def create_book(payload: BookCreateRequest, request: Request) -> BookResponse:
    """Add a new book to the AVL tree, title/author indexes, and SQLite."""
    library, db_path = _get_state(request)
    try:
        book = Book(
            isbn=payload.isbn,
            title=payload.title,
            author=payload.author,
            year=payload.year,
            category=payload.category,
            total_copies=payload.total_copies,
        )
        library.add_book(book)
        try:
            save_book_db(db_path, book)
        except Exception:
            _rebuild_from_db(request)
            raise
        return _book_to_response(book)
    except LibraryError as exc:
        _raise_http_error(exc)


@router.get("/books/search/isbn", response_model=BookResponse)
def search_book_by_isbn(request: Request, value: str = Query(..., min_length=1)) -> BookResponse:
    """Search for a book using the custom AVL tree."""
    library, _ = _get_state(request)
    book = library.search_by_isbn(value)
    if book is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": f"No book found with ISBN '{value}'."},
        )
    return _book_to_response(book)


@router.get("/books/search/title", response_model=BookResponse)
def search_book_by_title(request: Request, value: str = Query(..., min_length=1)) -> BookResponse:
    """Search by exact normalized title (title hash table -> ISBN -> AVL tree)."""
    library, _ = _get_state(request)
    book = library.search_by_title(value)
    if book is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": f"No book found with title '{value}'."},
        )
    return _book_to_response(book)


@router.get("/books/search/author", response_model=list[BookResponse])
def search_books_by_author(request: Request, value: str = Query(..., min_length=1)) -> list[BookResponse]:
    """Search by exact normalized author (author hash table -> ISBN list -> AVL tree)."""
    library, _ = _get_state(request)
    books = library.search_by_author(value)
    return [_book_to_response(b) for b in books]


@router.get("/books/{isbn}", response_model=BookResponse)
def get_book(isbn: str, request: Request) -> BookResponse:
    """Retrieve a single book by ISBN via the AVL tree."""
    library, _ = _get_state(request)
    book = library.search_by_isbn(isbn)
    if book is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": f"Book with ISBN '{isbn}' not found."},
        )
    return _book_to_response(book)


@router.patch("/books/{isbn}", response_model=BookResponse)
def update_book(isbn: str, payload: BookUpdateRequest, request: Request) -> BookResponse:
    """Update a book's metadata and synchronize all in-memory indexes and SQLite."""
    library, db_path = _get_state(request)
    try:
        updated = library.update_book(
            isbn,
            title=payload.title,
            author=payload.author,
            year=payload.year,
            category=payload.category,
            total_copies=payload.total_copies,
        )
        try:
            update_book_db(db_path, updated)
        except Exception:
            _rebuild_from_db(request)
            raise
        return _book_to_response(updated)
    except LibraryError as exc:
        _raise_http_error(exc)


@router.delete("/books/{isbn}")
def delete_book(isbn: str, request: Request) -> dict[str, str]:
    """Remove an unborrowed book from AVL, title/author indexes, and SQLite."""
    library, db_path = _get_state(request)
    try:
        removed = library.remove_book(isbn)
        try:
            delete_book_db(db_path, removed)
        except Exception:
            _rebuild_from_db(request)
            raise
        return {"message": f"Removed book '{removed.title}' (ISBN {removed.isbn})."}
    except LibraryError as exc:
        _raise_http_error(exc)


@router.get("/members", response_model=list[MemberResponse])
def list_members(request: Request, search: str | None = None) -> list[MemberResponse]:
    """List registered members; uses member hash table for exact ID or filters by name."""
    library, db_path = _get_state(request)
    if search and search.strip():
        query = search.strip()
        exact = library.get_member(query)
        if exact is not None:
            return [_member_to_response(exact)]
        q_lower = query.lower()
        results: list[MemberResponse] = []
        for row in get_all_members_db(db_path):
            member = library.get_member(row["member_id"])
            if member is not None and (
                q_lower in member.member_id.lower() or q_lower in member.name.lower()
            ):
                results.append(_member_to_response(member))
        return results

    all_rows = get_all_members_db(db_path)
    responses: list[MemberResponse] = []
    for row in all_rows:
        member = library.get_member(row["member_id"])
        if member is not None:
            responses.append(_member_to_response(member))
    return responses


@router.post("/members", response_model=MemberResponse, status_code=201)
def create_member(payload: MemberCreateRequest, request: Request) -> MemberResponse:
    """Register a new library member."""
    library, db_path = _get_state(request)
    try:
        member = Member(
            member_id=payload.member_id,
            name=payload.name,
            member_type=payload.member_type,
        )
        library.add_member(member)
        try:
            save_member_db(db_path, member)
        except Exception:
            _rebuild_from_db(request)
            raise
        return _member_to_response(member)
    except LibraryError as exc:
        _raise_http_error(exc)


@router.get("/members/{member_id}", response_model=MemberResponse)
def get_member(member_id: str, request: Request) -> MemberResponse:
    """Look up a member through the custom member hash table."""
    library, _ = _get_state(request)
    member = library.get_member(member_id)
    if member is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": f"Member '{member_id}' not found."},
        )
    return _member_to_response(member)


@router.patch("/members/{member_id}", response_model=MemberResponse)
def update_member(
    member_id: str, payload: MemberUpdateRequest, request: Request
) -> MemberResponse:
    """Update a member's profile fields."""
    library, db_path = _get_state(request)
    member = library.get_member(member_id)
    if member is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": f"Member '{member_id}' not found."},
        )
    try:
        validated = Member(
            member_id=member.member_id,
            name=member.name if payload.name is None else payload.name,
            member_type=(
                member.member_type
                if payload.member_type is None
                else payload.member_type
            ),
            borrowed_books=list(member.borrowed_books),
        )
        member.name = validated.name
        member.member_type = validated.member_type
        update_member_db(db_path, member)
        return _member_to_response(member)
    except LibraryError as exc:
        _raise_http_error(exc)


@router.delete("/members/{member_id}")
def delete_member(member_id: str, request: Request) -> dict[str, str]:
    """Remove a member only if they have no active borrowed books."""
    library, db_path = _get_state(request)
    try:
        removed = library.remove_member(member_id)
        try:
            delete_member_db(db_path, removed)
        except Exception:
            _rebuild_from_db(request)
            raise
        return {"message": f"Removed member '{removed.name}' ({removed.member_id})."}
    except LibraryError as exc:
        _raise_http_error(exc)


@router.post("/circulation/borrow")
def borrow_book(payload: CirculationRequest, request: Request) -> dict[str, Any]:
    """Borrow a book for a member, enforcing all rules inside LibrarySystem."""
    library, db_path = _get_state(request)
    loan_days = int(os.getenv("DEFAULT_LOAN_DAYS", "14"))
    try:
        library.borrow_book(payload.member_id, payload.isbn)
        member = library.get_member(payload.member_id)
        book = library.search_by_isbn(payload.isbn)
        assert member is not None and book is not None
        try:
            record_borrow_db(db_path, member, book, loan_days=loan_days)
        except Exception:
            _rebuild_from_db(request)
            raise
        return {
            "message": f"Book '{book.title}' borrowed by {member.member_id}.",
            "book": _book_to_response(book).model_dump(),
            "member": _member_to_response(member).model_dump(),
        }
    except LibraryError as exc:
        _raise_http_error(exc)


@router.post("/circulation/return")
def return_book(payload: CirculationRequest, request: Request) -> dict[str, Any]:
    """Return a borrowed book and restore availability."""
    library, db_path = _get_state(request)
    try:
        library.return_book(payload.member_id, payload.isbn)
        member = library.get_member(payload.member_id)
        book = library.search_by_isbn(payload.isbn)
        assert member is not None and book is not None
        try:
            record_return_db(db_path, member, book)
        except Exception:
            _rebuild_from_db(request)
            raise
        return {
            "message": f"Book '{book.title}' returned by {member.member_id}.",
            "book": _book_to_response(book).model_dump(),
            "member": _member_to_response(member).model_dump(),
        }
    except LibraryError as exc:
        _raise_http_error(exc)


@router.get("/circulation/member/{member_id}")
def get_member_circulation(member_id: str, request: Request) -> dict[str, Any]:
    """Return a member's current borrowed books (via DSA) and loan history (via SQLite)."""
    library, db_path = _get_state(request)
    member = library.get_member(member_id)
    if member is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": f"Member '{member_id}' not found."},
        )
    borrowed_books = [_book_to_response(b).model_dump() for b in library.list_borrowed_books(member_id)]
    return {
        "member": _member_to_response(member).model_dump(),
        "max_borrowed": MAX_BORROWED_PER_MEMBER,
        "borrowed_books": borrowed_books,
        "loan_history": get_member_loans_db(db_path, member.member_id),
    }


@router.get("/circulation/active")
def get_active_loans(request: Request) -> list[dict]:
    """Return all currently active loans."""
    _, db_path = _get_state(request)
    return get_active_loans_db(db_path)


@router.get("/reports/books/sorted-by-isbn", response_model=list[BookResponse])
def report_sorted_by_isbn(request: Request) -> list[BookResponse]:
    """Return all books in ascending ISBN order via AVL inorder traversal."""
    library, _ = _get_state(request)
    return [_book_to_response(b) for b in library.list_all_books()]


@router.get("/reports/books/available", response_model=list[BookResponse])
def report_available_books(request: Request) -> list[BookResponse]:
    """Return all books with at least one available copy."""
    library, _ = _get_state(request)
    return [_book_to_response(b) for b in library.list_available_books()]


@router.get("/reports/books/by-author", response_model=list[BookResponse])
def report_books_by_author(
    request: Request, author: str = Query(..., min_length=1)
) -> list[BookResponse]:
    """Return all books by an author using the author hash index and AVL tree."""
    library, _ = _get_state(request)
    return [_book_to_response(b) for b in library.list_books_by_author(author)]


@router.get("/reports/members/{member_id}/borrowed-books", response_model=list[BookResponse])
def report_member_borrowed_books(member_id: str, request: Request) -> list[BookResponse]:
    """Return all books currently borrowed by a member."""
    library, _ = _get_state(request)
    try:
        return [_book_to_response(b) for b in library.list_borrowed_books(member_id)]
    except LibraryError as exc:
        _raise_http_error(exc)


@router.get("/reports/overdue")
def report_overdue_loans(request: Request) -> list[dict]:
    """Return all active loans whose due date has passed."""
    _, db_path = _get_state(request)
    return get_overdue_loans_db(db_path)


@router.post("/demo/seed")
def seed_demo_data(request: Request) -> dict[str, Any]:
    """Idempotently seed 50 sample books and 20 sample members for demonstration."""
    library, db_path = _get_state(request)
    books_added, members_added = seed_sample_data_db(db_path, library, DEFAULT_CSV_PATH)
    return {
        "books_added": books_added,
        "members_added": members_added,
        "total_books": len(library.books),
        "total_members": len(library.members),
    }
