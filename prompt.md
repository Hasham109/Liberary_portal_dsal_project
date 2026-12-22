# Development Prompt — UET Library Management System (DSA CEA)

> **Purpose:** Paste this prompt into your AI coding assistant (for example, your IDE agent) to build the UET Library Management System described in the EE234L DSA Complex Engineering Activity brief.
>
> **Primary rule:** This is a Data Structures and Algorithms project, not merely a CRUD application. Implement the required data structures yourself and make the application use them for the operations specified below.

---

## 1. Your role

Act as a senior Python engineer, data-structures instructor, and careful software architect. Help build a clean, beginner-readable, well-tested **UET Library Management System** in Python.

The source of truth for the assignment is the supplied **EE234L: Data Structures and Algorithms — UET Library Management System, Complex Engineering Activity** brief. Follow its required terminology and constraints. Do not silently replace a required data structure with a Python dictionary, list, set, database, or third-party library.

The project should be understandable to a second-year Computer Science student who needs to explain the algorithms and demonstrate the implementation to an instructor. Prefer clear code, meaningful names, small functions, comments explaining non-obvious logic, and explicit tests over clever or unnecessarily advanced techniques.

## 2. Project objective

Build a Python library management system that manages:

- A catalogue with a capacity of **200 books**.
- A member database with a capacity of **50 members**.
- Book information: ISBN, title, author, year, category, and copy availability.
- Member information: member ID, name, member type, and borrowed ISBNs.
- Adding books and members.
- Searching books by ISBN, exact title, and author.
- Borrowing and returning books.
- Optional reports and optional CSV loading.

The assignment has a weightage of **30 marks**. Correct implementation and integration of the data structures are the main priority.

## 3. Mandatory data structures

### 3.1 Book catalogue — custom AVL tree

Implement an AVL tree from scratch.

- Key: ISBN stored as a **13-digit string**.
- Value: the complete `Book` object.
- Node fields: ISBN/key, Book object, left pointer, right pointer, and height.
- Required operations: insertion, search, and deletion.
- Required balancing: update heights, calculate balance factors, and rebalance after insertions and deletions.
- Implement left rotation and right rotation, and correctly handle LL, RR, LR, and RL cases.
- Implement inorder traversal so books can be listed in ascending ISBN order.
- Target complexity: O(log n) for insert/search/delete; O(n) for inorder traversal.

Do not use a library-provided AVL tree or a normal BST without balancing. ISBNs must remain strings; because valid ISBNs are fixed-width 13-digit strings, lexicographic ordering preserves their numeric ordering.

### 3.2 Title index — custom hash table with separate chaining

Implement a custom hash table. Do not use Python's built-in `dict` for the required title index.

- Key: normalized book title.
- Normalization: trim leading/trailing whitespace, convert to lowercase, and collapse repeated internal whitespace to one space.
- Value: ISBN string only (not a Book object).
- Collision handling: separate chaining using linked-list nodes.
- Required operations: insert, search, and delete; an update operation may also be included.
- Expected average lookup: O(1), assuming a reasonable load factor.
- Exact title matching is required; do not implement substring/fuzzy search as the required title lookup.

### 3.3 Author index — custom hash table plus singly linked ISBN list

- Key: normalized author name, using the same whitespace/case normalization approach.
- Value: a singly linked list of ISBN strings belonging to that author.
- One author can have multiple books.
- Hash-table collisions must still be handled using separate chaining.
- Author lookup should be average O(1) to find the author's ISBN list. Retrieving full details requires searching the AVL tree for each ISBN.
- Implement linked-list insertion, traversal, and removal of an ISBN. Keep `head` and `tail` pointers so append is O(1), while retaining singly linked nodes. Remove an author entry from the hash table when its last ISBN is removed.

**Important distinction:** There are two linked-list roles here:

1. The hash table's bucket chain stores colliding key/value entries.
2. The value of an author entry is a separate singly linked list of ISBNs.

Do not confuse these two lists.

### 3.4 Member database — custom hash table

- Key: member ID, for example `2025-EE-064`.
- Value: a `Member` object.
- Member fields: member ID, name, member type (the brief identifies student members), and a Python list of borrowed ISBN strings.
- Maximum: **5 borrowed books per member**.
- Implement insert, search, delete, and update operations for the hash-table abstraction.
- Expected average lookup/insertion/update: O(1).

The assignment explicitly asks for a simple Python list for each member's borrowed ISBNs. Do not replace this list with another linked list or hash table.

## 4. Data models

Create clear `Book` and `Member` models.

### Book

Recommended fields:

```python
isbn: str
title: str
author: str
year: int
category: str
total_copies: int
available_copies: int
```

The assignment's AVL description mentions available copies, while its optional CSV example contains `TotalCopies`. Keep both `total_copies` and `available_copies` so the application can enforce the inventory invariant:

```text
0 <= available_copies <= total_copies
```

When creating a new book, initialize `available_copies` to `total_copies` unless the input explicitly supplies a valid availability value.

### Member

Recommended fields:

```python
member_id: str
name: str
member_type: str
borrowed_books: list[str]
```

Initialize `borrowed_books` to an empty list. Enforce the five-book limit in the library service, not only in the user interface.

Use dataclasses if that makes the code clearer, but do not let a dataclass replace any required custom data structure.

## 5. System operations

Create a `LibrarySystem` class that coordinates all structures. The class must own:

- One AVL tree for the complete book catalogue.
- One title hash table (`normalized_title -> ISBN`).
- One author hash table (`normalized_author -> linked list of ISBNs`).
- One member hash table (`member_id -> Member`).

Implement these methods with clear return values and useful error messages:

```python
add_book(book)
add_member(member)
search_by_isbn(isbn)
search_by_title(title)
search_by_author(author)
borrow_book(member_id, isbn)
return_book(member_id, isbn)
```

Also implement the data-structure-level deletion methods required by the brief. A coordinated `remove_book(isbn)` service method is recommended so the AVL tree and both book indexes cannot become inconsistent. Optional reporting methods may include:

```python
list_all_books()
list_available_books()
list_books_by_author(author)
list_borrowed_books(member_id)
```

### Add-book workflow

1. Validate the ISBN and book fields.
2. Reject an ISBN already present in the AVL tree.
3. Apply the title-normalization function.
4. Apply the author-normalization function.
5. Check the title uniqueness policy described under engineering decisions below.
6. Insert the complete Book object into the AVL tree.
7. Insert normalized title -> ISBN into the title index.
8. Add ISBN to the author's ISBN linked list in the author index.
9. If any later insertion fails, roll back earlier changes or otherwise ensure that all three structures remain consistent.

### Add-member workflow

1. Validate member ID and name.
2. Reject a duplicate member ID.
3. Initialize an empty borrowed-books list if one was not supplied.
4. Enforce the 50-member capacity.
5. Insert the Member object into the member hash table.

### Search workflows

- ISBN: search the AVL tree directly.
- Title: normalize title -> search title hash table for ISBN -> search AVL tree for the Book object.
- Author: normalize author -> search author hash table for ISBN linked list -> for each ISBN, search AVL tree -> return the matching Book objects.

Do not iterate through the entire AVL tree for title or author search. That would violate the assignment's data-structure integration requirement.

### Borrow workflow

Implement `borrow_book(member_id, isbn)` with all checks performed **before** changing state:

1. Member must exist.
2. Book must exist.
3. `available_copies` must be greater than zero.
4. The member must currently have fewer than five borrowed ISBNs.
5. Apply the duplicate-borrow policy below.

If all checks pass:

- Decrease `book.available_copies` by one.
- Add the ISBN to `member.borrowed_books`.
- Return a clear success result.

If any check fails, return or raise a clear error and leave all data unchanged.

### Return workflow

Implement `return_book(member_id, isbn)`:

1. Member must exist.
2. Book must exist.
3. The ISBN must be present in that member's borrowed-books list.
4. The book's available copies must be below total copies.

If all checks pass:

- Remove one matching ISBN from the member's list.
- Increase `book.available_copies` by one.
- Return a clear success result.

Reject invalid returns without changing state. Never let available copies exceed total copies.

## 6. Engineering decisions for details not fully specified in the brief

The PDF does not settle every policy. Use these conservative defaults, document them in the README, and keep them easy to change if the instructor gives a different rule:

1. **Duplicate ISBN:** reject it.
2. **Duplicate normalized title:** reject it in the initial implementation because the required title index maps one title to one ISBN. If the instructor explicitly allows identical titles, change the value to a list of ISBNs only after documenting that deviation.
3. **Same member borrowing the same ISBN twice:** reject duplicate ISBNs in one member's borrowed list. This keeps the list as one record per borrowed title/ISBN. If the instructor expects multiple physical copies of one ISBN to be borrowable by the same member, confirm this rule before changing it.
4. **Inventory:** maintain both total and available copies; do not allow negative availability or availability above total copies.
5. **Delete a book:** reject removal while any copy is borrowed (`available_copies != total_copies`). On a successful removal, delete its ISBN from the AVL tree, title index, and author ISBN list. Remove the author hash-table key if its ISBN list becomes empty.
6. **Capacity:** reject attempts to exceed 200 books or 50 members. Count unique book records and member records, not physical copies.
7. **Title/author matching:** exact normalized matching only.
8. **Hash table sizing:** the assignment does not prescribe a bucket count. Use a reasonable initial capacity and preferably resize when the load factor exceeds 0.75; explain that resizing preserves average-case performance. If resizing makes the implementation unnecessarily difficult for the first milestone, start with a fixed capacity and document it, then add resizing after correctness tests pass.

Do not present these defaults as requirements written in the PDF. Label them as implementation policies.

## 7. Hash-table implementation expectations

Build a reusable custom `HashTable` class that supports string keys and generic values.

Suggested public methods:

```python
insert(key, value)
search(key)
update(key, value)
delete(key)
contains(key)
__len__()
```

Suggested behavior:

- `insert` rejects an existing key rather than silently overwriting it.
- `search` returns the stored value or `None` when absent.
- `update` changes an existing key and reports failure if the key is absent.
- `delete` removes a key and returns the removed value or a clear success indicator.
- Handle collision chains correctly, including deleting the head, middle, or tail node.
- Keep an accurate entry count.
- If implementing resizing, rehash every entry into the new bucket array.

Use a visible, understandable hash function (for example, a polynomial rolling hash over the key characters) rather than relying on a built-in dictionary. Do not use Python's `dict` internally to implement the required hash table.

## 8. Suggested project structure

Use a modular structure. At minimum, the assignment expects separate files for the AVL tree, hash table, and library system. The following structure is recommended:

```text
uet-library-management-system/
│
├── main.py
├── models.py
├── avl_tree.py
├── hash_table.py
├── linked_list.py             # optional if author list is not kept in hash_table.py
├── library_system.py
├── data/
│   └── books.csv              # optional sample data
├── tests/
│   ├── test_avl_tree.py
│   ├── test_hash_table.py
│   ├── test_library_system.py
│   └── test_borrow_return.py
├── README.md
├── prompt.md
└── implementation.md
```

Keep the code dependency-free where practical. The Python standard library is enough for the required application and tests. Use `unittest` or `pytest`; if using `pytest`, document how to install and run it.

## 9. Command-line interface

Build a straightforward menu-driven CLI only after the data structures and service layer work. A GUI or web application is not required by the brief and must not distract from the DSA implementation.

Suggested menu:

```text
========== UET LIBRARY MANAGEMENT SYSTEM ==========
1. Add book
2. Add member
3. Search book by ISBN
4. Search book by title
5. Search books by author
6. Borrow book
7. Return book
8. List all books (optional)
9. List available books (optional)
10. List member's borrowed books (optional)
11. Remove book (recommended)
0. Exit
```

Validate user input and handle invalid menu choices without crashing. Keep input/output code in `main.py`; do not put `input()` calls inside AVL or hash-table classes.

## 10. Testing requirements and acceptance criteria

The assignment requires comprehensive testing with **at least 50 books and 20 members**, plus edge cases such as an empty library and borrowing when a book is unavailable.

Write tests for all of the following:

### AVL tree

- Insert one node and search for it.
- Insert several keys and verify inorder traversal is sorted.
- Force LL, RR, LR, and RL insertion cases.
- Delete a leaf, a one-child node, a two-child node, and the root.
- Verify height and balance factor after insertions and deletions.
- Search for a missing ISBN.
- Reject duplicate ISBNs.

### Hash table and linked lists

- Insert, search, update, and delete keys.
- Force collisions using a deliberately small capacity or test hash function.
- Delete the head, middle, and tail of a collision chain.
- Verify that colliding entries remain searchable after deletion.
- Verify author ISBN linked-list insertion, traversal, duplicate handling, and removal.
- Verify an author entry is removed when its final ISBN is removed.

### Library workflows

- Add a book and verify all three book structures were updated.
- Search the same book by ISBN, title, and author.
- Add a member and retrieve that member by ID.
- Reject duplicate ISBN, duplicate title under the chosen policy, and duplicate member ID.
- Borrow an available book and verify both availability and member list changed.
- Reject a missing member, missing book, unavailable book, and sixth borrowing attempt.
- Reject a duplicate ISBN borrowing attempt under the chosen policy.
- Return a borrowed book and verify both structures changed.
- Reject returning a book the member did not borrow.
- Verify availability never becomes negative or exceeds total copies.
- Verify removing a borrowed book is rejected.
- Verify removing an unborrowed book removes it from the AVL tree, title index, and author index.
- Load a sample of at least 50 books and 20 members for the assignment demonstration.

### AVL invariant checker

Create a test helper that recursively verifies:

- The BST ordering property is valid.
- Stored node heights are correct.
- Every node's balance factor is in {-1, 0, 1}.

Do not rely only on printed tree output.

## 11. Complexity analysis to document

Include a table in the README/report with the following expected complexities (state that hash-table figures are average-case):

| Operation | Expected complexity |
|---|---:|
| AVL insert/search/delete | O(log n) |
| AVL inorder traversal | O(n) |
| Title search (hash lookup + AVL lookup) | O(log n) average overall |
| Author search with k matching books | O(1 + k log n) average |
| Member hash lookup/insert/update | O(1) average |
| Borrow/return | O(log n) average, with the member list bounded by five items |

Use `n` for the number of books and `k` for the number of books associated with the author.

## 12. Required documentation and final deliverables

The project brief asks for:

1. Well-commented Python source code.
2. Separate files for the AVL tree, hash table, and library system.
3. Comprehensive tests for at least 50 books and 20 members.
4. A structured report prepared using TeXstudio and exported as PDF.
5. A demo video of no more than five minutes.
6. Groups of 2–3 students; document each person's contribution in the README.
7. Cite external references and ensure the code is the team's own work.

The report should contain:

1. Introduction and project objectives.
2. Data Structures Integration.
3. Implementation of operations, algorithms, and time-complexity analysis.
4. Testing, results, and screenshots.
5. Challenges faced and their solutions.
6. Individual contributions of team members.
7. Conclusion and references.

The demo should show adding books/members, all three search methods, borrowing, returning, and optional report generation.

## 13. Development workflow — follow this order

Do not generate the entire application in one untested code dump. Work incrementally:

1. Inspect the existing workspace and preserve any useful user files.
2. Create the folder structure and define the data models.
3. Implement and test the AVL tree independently.
4. Implement and test the hash table independently.
5. Implement and test the author ISBN linked list.
6. Integrate all structures in `LibrarySystem`.
7. Implement borrowing, returning, and coordinated book removal.
8. Write the CLI.
9. Add sample data and tests for at least 50 books and 20 members.
10. Write the README with setup, run, test, architecture, assumptions, complexity, and team-contribution sections.
11. Run the full test suite, fix failures, and report the actual results.

At the end of each phase:

- List the files created or changed.
- Explain the important design decisions in beginner-friendly language.
- Run the relevant tests and show their actual pass/fail results.
- Do not claim tests passed unless they were actually run.
- Do not leave placeholder methods, `pass` statements, fake implementations, or TODOs in required functionality.

If the workspace already contains code, inspect it before changing anything. Avoid overwriting work without understanding it.

## 14. Final quality checklist

Before declaring the project complete, verify all of these:

- [ ] Custom AVL tree is used for the book catalogue.
- [ ] AVL insert, search, delete, rotations, height updates, balance factors, and inorder traversal work.
- [ ] Custom hash table uses separate chaining with linked lists.
- [ ] Title index stores only ISBN values.
- [ ] Author index stores a singly linked list of ISBNs per author.
- [ ] Member database is a hash table.
- [ ] Each member's borrowed ISBNs are stored in a Python list.
- [ ] Five-book maximum is enforced in the service layer.
- [ ] Book availability is updated on successful borrow and return.
- [ ] Title and author searches resolve full Book objects through the AVL tree.
- [ ] Duplicate and invalid operations are handled safely.
- [ ] All indexes remain synchronized after adding/removing books.
- [ ] Tests cover required edge cases and at least 50 books/20 members.
- [ ] README explains the design, complexity, assumptions, and how to run the project.
- [ ] Demo flow fits within five minutes.

**Start now with workspace inspection and Phase 1. Do not skip straight to the CLI.**
