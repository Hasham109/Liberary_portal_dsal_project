# UET Library Management System (Full-Stack DSA Edition)

A full-stack **UET Library Management System** built for the **EE234L Data Structures and Algorithms Complex Engineering Activity (CEA)**.

The frontend is a responsive **React + TypeScript** web application. The backend is a **Python + FastAPI** service powered by custom-built **AVL Tree**, **Chained Hash Tables**, and **Singly Linked Lists**—with **SQLite** used strictly for durable persistence across restarts.

---

## Key Features

- **Custom AVL Tree (`backend/app/dsa/avl_tree.py`):** Stores complete `Book` records keyed by 13-digit ISBN strings, supporting `insert`, `search`, `delete`, LL/RR/LR/RL rotations, height/balance-factor updates, and `inorder_traversal`.
- **Custom Chained Hash Tables (`backend/app/dsa/hash_table.py`):** Polynomial rolling hash with separate chaining (`BucketChainNode`) and prime-capacity resizing above 0.75 load factor:
  - `title_index`: normalized title -> ISBN string
  - `author_index`: normalized author -> `ISBNLinkedList`
  - `members`: `member_id` -> `Member`
- **Custom Author ISBN Linked List (`backend/app/dsa/linked_list.py`):** Singly linked list with `head` and `tail` pointers (`AuthorISBNNode`) per author.
- **SQLite Persistence (`backend/app/database.py`):** Saves books, members, loan history (14-day due dates), and activity logs, and rebuilds all four in-memory DSA structures on startup.
- **React + TypeScript GUI (`frontend/`):** Dashboard overview, Books catalogue (ISBN/title/author search + Add/Edit/Remove), Members directory & profile, Circulation Desk (Borrow/Return), and Reports with CSV export.

---

## Architecture

See [docs/architecture.md](docs/architecture.md) for the full diagram. Request flow:

`React Page` -> `FastAPI Route (routes.py)` -> `LibrarySystem (library_system.py)` -> `Custom DSA (AVLTree / HashTable / ISBNLinkedList)` + `SQLite (database.py)`

### Learning & Demo Documentation

- [docs/dsa_explanation_guide.md](docs/dsa_explanation_guide.md) — Plain-English explanation of every data structure and design choice.
- [docs/dsa_trace_examples.md](docs/dsa_trace_examples.md) — Hand-worked traces for AVL rotations, deletion, hash collisions, linked lists, search, borrow, and return.
- [docs/instructor_demo_script.md](docs/instructor_demo_script.md) — 3–5 minute live demonstration script.

---

## Setup & Running Locally

### 1. Backend (FastAPI + Python 3.12)

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

FastAPI interactive API docs are available at `http://127.0.0.1:8000/docs`.

### 2. Frontend (React + TypeScript + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser, then click **Seed 50 Books / 20 Members** on the Overview page to populate the sample dataset from `backend/data/books.csv`.

---

## Running Tests

### Backend (`pytest`)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Build Check
```bash
cd frontend
npm run build
```

---

## Implementation Policies (Assumptions)

Where the CEA brief left edge-case policies open, the following conservative defaults are enforced in `LibrarySystem`:

1. **Duplicate ISBN:** Rejected (`DuplicateISBNError`, HTTP `409`).
2. **Duplicate Normalized Title:** Rejected (`DuplicateTitleError`, HTTP `409`) because the required title index maps one normalized title to one ISBN.
3. **Duplicate Borrow by Same Member:** Rejected (`DuplicateBorrowError`, HTTP `409`).
4. **Five-Book Borrowing Limit:** Enforced inside `LibrarySystem.borrow_book()` (`BorrowLimitExceededError`, HTTP `409`).
5. **Deleting a Borrowed Book:** Rejected (`BookCurrentlyBorrowedError`, HTTP `409`) while `available_copies != total_copies`.
6. **Capacity Limits:** Enforced at **200** unique books and **50** members.
7. **Exact Normalized Matching:** `normalize_text()` trims, lowercases, and collapses internal whitespace for title and author lookups.

---

## Complexity Analysis

Let `n` be the number of books in the AVL tree and `k` be the number of books by a queried author. Hash-table complexities are average-case.

| Operation | Expected Complexity |
|---|---:|
| AVL insert / search / delete | O(log n) |
| AVL inorder traversal | O(n) |
| Title lookup + AVL lookup | O(log n) average |
| Author lookup with `k` books | O(1 + k log n) average |
| Member hash lookup / insert / update | O(1) average |
| Borrow / return (member list bounded to 5) | O(log n) average |

---

## Team Contributions

> Update with your actual team member names before submission.

| Member Name | Contribution |
|---|---|
| Team Member 1 | Custom AVL tree (`avl_tree.py`), rotations, and AVL invariant tests |
| Team Member 2 | Custom hash table (`hash_table.py`), ISBN linked list (`linked_list.py`), and collision tests |
| Team Member 3 | `LibrarySystem`, SQLite persistence (`database.py`), FastAPI routes (`routes.py`), React GUI (`frontend/`), and docs |
