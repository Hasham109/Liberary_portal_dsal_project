# Instructor Demo Script (3–5 Minutes) — UET Library Management System

Use this concise walkthrough when demonstrating the project to your instructor.

---

## 0:00–0:45 — Architecture & Data Structures Overview
- Open the **Overview** page (`/dashboard`) and point out that the React UI talks to a Python **FastAPI** backend (`backend/app/routes.py`), which delegates every operation to `LibrarySystem` (`backend/app/library_system.py`).
- Explain the four custom in-memory data structures:
  1. `AVLTree` (`books`): stores complete `Book` objects keyed by 13-digit ISBN (`O(log n)`).
  2. `HashTable` (`title_index`): maps normalized title -> ISBN (`O(1)` average).
  3. `HashTable` (`author_index`): maps normalized author -> `ISBNLinkedList` (`O(1)` average + `k log n`).
  4. `HashTable` (`members`): maps `member_id` -> `Member` with a Python `list` of up to 5 borrowed ISBNs.
- Click **Seed 50 Books / 20 Members** (if not already seeded) to show live metrics updating.

## 0:45–1:45 — Add Book & Three Search Modes
- Go to **Books** (`/books`) and click **Add Book** (or search an existing book):
  - **ISBN Search:** Queries `AVLTree.search(isbn)` directly (`O(log n)`).
  - **Exact Title Search:** Normalizes `"  clean   CODE "` -> `"clean code"`, looks up ISBN in `title_index`, then fetches the `Book` from `AVLTree`.
  - **Author Search:** Looks up `"robert martin"` in `author_index` to get the `ISBNLinkedList`, then resolves each ISBN in `AVLTree`.

## 1:45–3:00 — Borrow & Return (Circulation Desk)
- Go to **Circulation** (`/circulation`):
  - Select member `2025-EE-001`, enter ISBN `9780132350884` (*Clean Code*), and click **Confirm Borrow**.
  - Point out that `LibrarySystem.borrow_book()` validates member existence, book existence, `available_copies > 0`, `< 5` borrowed books, and no duplicate borrow **before** updating `available_copies` and `member.borrowed_books`.
  - Switch to the **Return Book** tab, return the book, and show `available_copies` restored.

## 3:00–3:45 — Edge Cases & Persistence
- Show one validation guard: try deleting a book that has borrowed copies (blocked with `409 Conflict` so members never hold dangling ISBNs), or try borrowing a 6th book.
- Mention that SQLite (`backend/app/database.py`) persists records across restarts and rebuilds all four in-memory DSA structures on startup.

## 3:45–4:30 — Reports & Tests
- Open **Reports** (`/reports`) and run **All Books Sorted by ISBN** (uses `AVLTree.inorder_traversal()` in `O(n)`).
- Show `pytest` passing in the terminal (`backend\.venv\Scripts\python.exe -m pytest -v`).
