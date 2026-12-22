# System Architecture — UET Library Management System

## Overview

The UET Library Management System uses a clean, easy-to-trace full-stack architecture:

```text
┌──────────────────────────────────────────────────────────┐
│                 React + TypeScript GUI                    │
│     Overview | Books | Members | Circulation | Reports   │
└────────────────────────────┬─────────────────────────────┘
                             │ HTTP / JSON (REST API)
┌────────────────────────────▼─────────────────────────────┐
│                   FastAPI Routes (`routes.py`)            │
│   Validate HTTP input -> call one LibrarySystem method   │
│   -> return structured JSON response                     │
└────────────────────────────┬─────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────┐
│               LibrarySystem (`library_system.py`)         │
│   Coordinates validation, workflows, and synchronization │
└──────────────┬───────────────────────────┬───────────────┘
               │                           │
┌──────────────▼──────────────┐  ┌─────────▼───────────────┐
│   Custom In-Memory DSA      │  │  SQLite (`database.py`) │
│   - AVLTree (ISBN -> Book)  │  │  - books                │
│   - HashTable (Title->ISBN) │  │  - members              │
│   - HashTable (Author->List)│  │  - loans                │
│   - ISBNLinkedList          │  │  - activity_logs        │
│   - HashTable (Members)     │  │  (Persistence only)     │
└─────────────────────────────┘  └─────────────────────────┘
```

## Key Architectural Rules

1. **DSA Core Powers All Required Searches:**
   - ISBN search queries the custom **AVL Tree** directly (`O(log n)`).
   - Title search queries the **Title Hash Table** for the ISBN (`O(1)` average), then looks up the full `Book` in the **AVL Tree** (`O(log n)`).
   - Author search queries the **Author Hash Table** for an **ISBN Linked List** (`O(1)` average), then looks up each ISBN in the **AVL Tree** (`O(1 + k log n)` average).
   - Member lookup queries the **Member Hash Table** (`O(1)` average).
2. **SQLite Is Only for Persistence:**
   - On startup, records are loaded from SQLite to rebuild all four in-memory data structures.
   - Required searches never bypass the in-memory DSA structures with `SELECT` queries.
3. **Single Authoritative Book Storage:**
   - Only the AVL Tree stores complete `Book` objects. The title and author indexes store ISBN references only, keeping `available_copies` synchronized in one place.
