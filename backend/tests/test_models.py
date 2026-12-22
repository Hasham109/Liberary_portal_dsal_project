"""Unit tests for domain models, validation, normalization, and health endpoint."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from app.dsa.normalization import normalize_text, validate_isbn
from app.main import app
from app.models import (
    MAX_BOOKS,
    MAX_BORROWED_PER_MEMBER,
    MAX_MEMBERS,
    Book,
    Member,
    ValidationError,
)


def test_capacity_constants() -> None:
    assert MAX_BOOKS == 200
    assert MAX_MEMBERS == 50
    assert MAX_BORROWED_PER_MEMBER == 5


def test_normalize_text() -> None:
    assert normalize_text("  Clean   Code  ") == "clean code"
    assert normalize_text("ROBERT\t\nMartin") == "robert martin"
    with pytest.raises(TypeError):
        normalize_text(123)  # type: ignore[arg-type]


def test_validate_isbn_preserves_leading_zeroes() -> None:
    assert validate_isbn("0123456789012") is True
    assert validate_isbn("9780132350884") is True
    assert validate_isbn("12345") is False
    assert validate_isbn("978013235088X") is False
    assert validate_isbn(9780132350884) is False  # type: ignore[arg-type]


def test_book_creation_and_invariants() -> None:
    book = Book(
        isbn="0123456789012",
        title="  Clean Code ",
        author=" Robert Martin ",
        year=2008,
        category="Programming",
        total_copies=3,
    )
    assert book.isbn == "0123456789012"
    assert book.title == "Clean Code"
    assert book.available_copies == 3

    with pytest.raises(ValidationError):
        Book(
            isbn="123",
            title="Bad ISBN",
            author="Author",
            year=2020,
            category="CS",
            total_copies=1,
        )

    with pytest.raises(ValidationError):
        Book(
            isbn="9780132350884",
            title="Bad Stock",
            author="Author",
            year=2020,
            category="CS",
            total_copies=2,
            available_copies=3,
        )

    with pytest.raises(ValidationError):
        Book(
            isbn="9780132350884",
            title="Zero Stock",
            author="Author",
            year=2020,
            category="CS",
            total_copies=0,
        )


def test_member_creation_has_independent_borrowed_list() -> None:
    m1 = Member(member_id="2025-EE-064", name="Hamza")
    m2 = Member(member_id="2025-EE-065", name="Ayesha")
    m1.borrowed_books.append("9780132350884")

    assert m1.member_type == "student"
    assert m2.borrowed_books == []

    with pytest.raises(ValidationError):
        Member(member_id="   ", name="Empty ID")


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "UET Library Management System",
    }
