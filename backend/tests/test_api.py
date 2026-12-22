"""API integration tests for FastAPI endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def test_end_to_end_api_workflow(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "api_test.db")
    client = TestClient(app)

    # 1. Health
    assert client.get("/api/health").status_code == 200

    # 2. Add book
    book_payload = {
        "isbn": "9780132350884",
        "title": "Clean Code",
        "author": "Robert Martin",
        "year": 2008,
        "category": "Programming",
        "total_copies": 2,
    }
    res = client.post("/api/books", json=book_payload)
    assert res.status_code == 201
    assert res.json()["available_copies"] == 2

    # Duplicate ISBN -> 409
    assert client.post("/api/books", json=book_payload).status_code == 409

    # 3. Add member
    member_payload = {
        "member_id": "2025-EE-064",
        "name": "Hamza",
        "member_type": "student",
    }
    res = client.post("/api/members", json=member_payload)
    assert res.status_code == 201

    # 4. Search by ISBN, title, and author
    assert client.get("/api/books/search/isbn?value=9780132350884").status_code == 200
    assert client.get("/api/books/search/title?value=  clean   CODE ").status_code == 200
    author_res = client.get("/api/books/search/author?value=robert martin")
    assert author_res.status_code == 200
    assert len(author_res.json()) == 1

    # Missing search -> 404
    assert client.get("/api/books/search/isbn?value=9780000009999").status_code == 404

    # 5. Borrow book
    borrow_res = client.post(
        "/api/circulation/borrow",
        json={"member_id": "2025-EE-064", "isbn": "9780132350884"},
    )
    assert borrow_res.status_code == 200
    assert borrow_res.json()["book"]["available_copies"] == 1
    assert borrow_res.json()["member"]["borrowed_count"] == 1

    # Deleting a borrowed book -> 409
    assert client.delete("/api/books/9780132350884").status_code == 409

    # Dashboard summary reflects live state
    summary = client.get("/api/dashboard/summary").json()
    assert summary["unique_books"] == 1
    assert summary["borrowed_copies"] == 1
    assert summary["registered_members"] == 1

    # 6. Return book
    return_res = client.post(
        "/api/circulation/return",
        json={"member_id": "2025-EE-064", "isbn": "9780132350884"},
    )
    assert return_res.status_code == 200
    assert return_res.json()["book"]["available_copies"] == 2
    assert return_res.json()["member"]["borrowed_count"] == 0

    # 7. Reports
    assert len(client.get("/api/reports/books/sorted-by-isbn").json()) == 1
    assert len(client.get("/api/reports/books/available").json()) == 1
    assert len(client.get("/api/reports/books/by-author?author=Robert Martin").json()) == 1

    # 8. Update and delete book
    patch_res = client.patch("/api/books/9780132350884", json={"total_copies": 4})
    assert patch_res.status_code == 200
    assert patch_res.json()["available_copies"] == 4

    del_res = client.delete("/api/books/9780132350884")
    assert del_res.status_code == 200
    assert client.get("/api/books/9780132350884").status_code == 404


def test_seed_endpoint_populates_50_books_and_20_members(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "seed_api.db")
    client = TestClient(app)

    res = client.post("/api/demo/seed")
    assert res.status_code == 200
    data = res.json()
    assert data["total_books"] == 50
    assert data["total_members"] == 20
