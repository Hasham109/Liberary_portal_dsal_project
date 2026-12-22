# Implementation Blueprint — UET Library Management System

## 1. Document purpose

This document is the technical development plan for the **UET Library Management System** assigned in the EE234L Data Structures and Algorithms Complex Engineering Activity (CEA).

It translates the assignment brief into an implementable design: modules, classes, fields, method contracts, algorithms, invariants, workflows, testing, and a suggested development sequence.

### 1.1 Source requirements

The assignment specifies:

- Book catalogue capacity: **200 books**.
- Member database capacity: **50 members**.
- A custom AVL tree for complete book records, keyed by 13-digit ISBN strings.
- A title hash table mapping normalized title to ISBN.
- An author hash table mapping normalized author name to a singly linked list of ISBNs.
- A member hash table mapping member ID to a member object.
- A Python list of borrowed ISBNs per member, limited to five books.
- Insert/search/delete operations for the data structures, AVL balancing, and inorder traversal.
- Search by ISBN, exact title, and author.
- Borrowing and returning with availability and borrowing-limit checks.
- Comprehensive testing, including at least 50 books and 20 members.
- Well-commented Python code, separate modules for the AVL tree, hash table, and library system, a report, and a demo video of at most five minutes.

The brief identifies file I/O and the reporting functions as optional. The report is to be prepared using TeXstudio and should contain the sections listed in the assignment.

## 2. Scope and priorities

### 2.1 Must-have

1. Book and member models.
2. AVL tree implementation from scratch.
3. Hash table implementation from scratch using separate chaining.
4. Author ISBN singly linked list.
5. Library-system integration.
6. Add book/member and the three book search methods.
7. Borrow and return operations.
8. Validation and edge-case handling.
9. Tests and sample data for at least 50 books and 20 members.

### 2.2 Recommended after the core is stable

- Coordinated `remove_book` service method.
- Optional reports: available books, sorted books, books by author, books borrowed by member.
- CSV import using the format in the assignment.
- Simple menu-driven command-line interface.
- README, screenshots, and demo script.

A GUI, web server, authentication system, database, or cloud deployment is outside the assignment's stated requirements. Do not spend time on these before the required DSA implementation is complete.

## 3. Proposed project structure

```text
uet-library-management-system/
│
├── main.py                    # CLI only; handles user input/output
├── models.py                  # Book and Member data models
├── avl_tree.py                # Custom AVL tree
├── hash_table.py              # Custom chained hash table
├── linked_list.py             # Author ISBN linked list (or keep it in hash_table.py)
├── library_system.py          # Coordinates all structures and workflows
├── data/
│   └── books.csv              # Optional sample CSV data
├── tests/
│   ├── __init__.py
│   ├── test_avl_tree.py
│   ├── test_hash_table.py
│   ├── test_linked_list.py
│   └── test_library_system.py
├── README.md
├── prompt.md
└── implementation.md
```

The PDF explicitly recommends separate files named `avl_tree.py`, `hash_table.py`, and `library_system.py`. The other modules above are organizational additions, not assignment requirements. If the team prefers fewer files, the author ISBN list can live inside `hash_table.py` and the models can be defined at the top of `library_system.py`; keep responsibilities clearly separated either way.

## 4. Architecture and data ownership

The `LibrarySystem` object owns four structures:

```text
                         LibrarySystem
                               |
          +--------------------+--------------------+
          |                    |                    |
          v                    v                    v
      AVL Tree           Title Hash Table      Author Hash Table
   ISBN -> Book           title -> ISBN        author -> ISBN list
          |
          |                                      
          +--------------------+                 
                               |
                               v
                       Member Hash Table
                       member ID -> Member
```

The Member Hash Table is independent of the book indexes. Borrow/return operations connect the member record and the main AVL book record.

### 4.1 Authoritative book storage

The AVL tree is the single authoritative storage location for complete `Book` objects. The title and author indexes contain ISBN references only. This is important: do not store separate full copies of a book in the title and author indexes. A borrow/return should update the `Book` object stored in the AVL tree.

### 4.2 Consistency invariants

At every stable point in the program:

1. Every book in the AVL tree has exactly one corresponding title-index entry under its normalized title.
2. Every book in the AVL tree appears exactly once in the ISBN list for its normalized author.
3. Every ISBN in the title index resolves to a book in the AVL tree.
4. Every ISBN in an author ISBN list resolves to a book in the AVL tree.
5. Every member ID in the member table maps to one `Member` object.
6. `0 <= book.available_copies <= book.total_copies`.
7. `len(member.borrowed_books) <= 5`.
8. Under the recommended policy, one member's borrowed list contains no duplicate ISBN.
9. An ISBN recorded in a member's borrowed list must resolve to an existing book.

These invariants should guide both code and tests.

## 5. Data models

### 5.1 `Book`

Recommended implementation in `models.py`:

```python
from dataclasses import dataclass

@dataclass
class Book:
    isbn: str
    title: str
    author: str
    year: int
    category: str
    total_copies: int
    available_copies: int
```

**Field decisions:**

- `isbn`: string, exactly 13 decimal digits.
- `title`: original display title. Preserve the user's capitalization for output; normalize only for the title index.
- `author`: original display name. Preserve for output; normalize only for the author index.
- `year`: integer. Validate that input is an integer; the PDF does not prescribe a year range.
- `category`: string.
- `total_copies`: total physical copies owned by the library. This is also the CSV column in the assignment.
- `available_copies`: number not currently borrowed.

The assignment's book-object description names available copies; its CSV format names `TotalCopies`. Storing both fields is a recommended way to represent the inventory correctly. On initial creation, set `available_copies = total_copies`.

### 5.2 `Member`

```python
from dataclasses import dataclass, field

@dataclass
class Member:
    member_id: str
    name: str
    member_type: str = "student"
    borrowed_books: list[str] = field(default_factory=list)
```

Do not use `borrowed_books: list[str] = []` as a dataclass default because that would share one mutable list between instances. `default_factory=list` creates a separate list per member.

The PDF gives an example member ID and calls out student as the member type. It does not define a list of other member categories. Keep the model flexible, but do not invent extra member categories as a requirement.

## 6. Normalization and validation helpers

Place shared helpers in `models.py` or a small `utils.py` module.

### 6.1 Text normalization

The title and author keys must be lowercase and contain no extra spaces. Use one helper:

```python
def normalize_text(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Text value must be a string")
    return " ".join(value.strip().lower().split())
```

Examples:

```text
"  Clean   Code "  -> "clean code"
"ROBERT Martin"    -> "robert martin"
```

Use exact matching after normalization. Do not use partial search for the required title or author operations.

### 6.2 ISBN validation

Validate ISBNs as strings, not integers, so leading zeros (if ever used in another ISBN scheme) are not lost. The supplied examples are 13-digit numeric strings.

```python
def validate_isbn(isbn: str) -> bool:
    return isinstance(isbn, str) and len(isbn) == 13 and isbn.isdigit()
```

A more complete ISBN-13 checksum validator can be added, but it is not explicitly required by the assignment. Do not reject examples or test values without explaining the added validation rule.

### 6.3 Copy-count validation

- `total_copies` must be a positive integer.
- `available_copies` must be an integer between zero and total copies.
- For a new book, availability defaults to total copies.
- After every successful operation, preserve the inventory invariant.

### 6.4 Capacity validation

- Reject the 201st unique book record.
- Reject the 51st member record.
- These capacities count catalogue records and member accounts, not physical copies.

## 7. AVL tree design (`avl_tree.py`)

### 7.1 Node structure

```python
class AVLNode:
    def __init__(self, isbn, book):
        self.isbn = isbn
        self.book = book
        self.left = None
        self.right = None
        self.height = 1
```

A `None` child has height zero; a newly created leaf has height one. Use this convention consistently.

### 7.2 Tree class API

```python
class AVLTree:
    def insert(self, isbn: str, book: Book) -> None: ...
    def search(self, isbn: str) -> Book | None: ...
    def delete(self, isbn: str) -> Book | None: ...
    def inorder_traversal(self) -> list[Book]: ...
    def __len__(self) -> int: ...
```

The exact return convention may vary, but document it. Recommended behavior:

- `insert`: raises `ValueError` for a duplicate ISBN; otherwise inserts and returns `None`.
- `search`: returns the `Book` object or `None`.
- `delete`: returns the removed `Book` object or `None` if not found.
- `inorder_traversal`: returns Book objects in ascending ISBN order.

### 7.3 Internal helpers

Implement private helpers:

```python
_height(node)
_update_height(node)
_balance_factor(node)
_rotate_left(node)
_rotate_right(node)
_insert(node, isbn, book)
_search(node, isbn)
_delete(node, isbn)
_min_value_node(node)
_inorder(node, output)
```

Keep public methods small and delegate recursion to private helpers.

### 7.4 Balance and rotations

Use:

```text
balance_factor(node) = height(node.left) - height(node.right)
```

A valid AVL node has balance factor -1, 0, or +1.

After recursive insertion or deletion:

1. Update the current node's height.
2. Calculate its balance factor.
3. Apply the appropriate rotation if the node is unbalanced.

Rotation cases:

| Case | Condition | Action |
|---|---|---|
| LL | balance > 1 and inserted/deleted key is in left-left side | Right rotation |
| RR | balance < -1 and key is in right-right side | Left rotation |
| LR | balance > 1 and key is in left-right side | Left rotate left child, then right rotate node |
| RL | balance < -1 and key is in right-left side | Right rotate right child, then left rotate node |

For deletion, choose rotations based on the child subtree's balance factor rather than relying only on the deleted key's path. The implementation must correctly rebalance all ancestors on the way back up the recursion.

### 7.5 Duplicate handling

ISBN is the unique tree key. Reject duplicate ISBNs. Do not insert a second node with the same ISBN.

### 7.6 Inorder traversal

Perform left subtree -> current node -> right subtree. Because ISBN keys have fixed length and consist only of digits, this produces ascending ISBN order.

### 7.7 AVL testing helper

Create a test-only recursive validator that returns subtree height and verifies:

- keys follow BST ordering constraints;
- each stored height equals `1 + max(left_height, right_height)`;
- absolute balance factor is no greater than one.

Run it after every insertion/deletion in test sequences, not just at the end.

## 8. Hash table design (`hash_table.py`)

### 8.1 Generic bucket-chain node

```python
class HashNode:
    def __init__(self, key, value, next_node=None):
        self.key = key
        self.value = value
        self.next = next_node
```

This node represents one key/value entry in a bucket collision chain.

### 8.2 Table class API

```python
class HashTable:
    def insert(self, key, value) -> None: ...
    def search(self, key): ...
    def update(self, key, value) -> bool: ...
    def delete(self, key): ...
    def contains(self, key) -> bool: ...
    def __len__(self) -> int: ...
```

Recommended semantics:

- `insert`: reject duplicate keys with `ValueError`.
- `search`: return value or `None` when absent.
- `update`: update only if the key already exists; return `True`/`False`.
- `delete`: unlink the key and return its value, or `None` if missing.
- `contains`: use search logic to report whether a key exists.

### 8.3 Hash function

Use an understandable string hash, such as a polynomial rolling hash:

```python
def _hash(self, key: str) -> int:
    value = 0
    for character in key:
        value = (value * 31 + ord(character)) % self.capacity
    return value
```

Validate or convert keys consistently. All required keys are strings (ISBNs, normalized names, member IDs).

Do not implement the required table using a Python dictionary. A list of bucket-head pointers is appropriate because the table itself must use chaining.

### 8.4 Collision handling

For each key:

1. Compute its bucket index.
2. Start at the bucket's head node.
3. Traverse the chain to find a matching key.
4. Insert or modify the correct node.

Deletion must correctly handle three cases:

- deleting the head node;
- deleting a middle node;
- deleting the tail node.

Do not lose the rest of the chain when deleting one entry.

### 8.5 Resizing

The assignment does not prescribe a capacity or resizing policy. Recommended implementation:

- Start with a prime capacity such as 53.
- Track the number of entries.
- Resize to a larger prime capacity when load factor `size / capacity` exceeds 0.75.
- Reinsert/rehash all existing entries into the new bucket array.

Resizing is an engineering improvement, not a stated assignment requirement. Implement it only after basic chaining and deletion pass their tests. If kept fixed-size, choose a capacity suitable for 200 books/50 members and document that decision.

## 9. Author ISBN linked list (`linked_list.py` or within `hash_table.py`)

The author index needs a value that is a singly linked list of ISBN strings. This is separate from the hash table's bucket-chain nodes.

### 9.1 Node and list

```python
class ISBNNode:
    def __init__(self, isbn, next_node=None):
        self.isbn = isbn
        self.next = next_node

class ISBNLinkedList:
    def append(self, isbn: str) -> None: ...
    def remove(self, isbn: str) -> bool: ...
    def contains(self, isbn: str) -> bool: ...
    def to_list(self) -> list[str]: ...
    def __len__(self) -> int: ...
```

Recommended behavior:

- Do not add the same ISBN twice to one author's list.
- `remove` removes one matching ISBN and correctly handles head/middle/tail cases.
- Keep a head pointer; a tail pointer is optional. If maintaining a tail pointer, update it correctly after deletions.
- `to_list` is useful for service-level iteration and tests; it is not the underlying storage.

### 9.2 Author hash-table value

Store:

```text
author_hash_table[normalized_author] = ISBNLinkedList
```

When a new book is added:

- If the normalized author key exists, append the ISBN to that list.
- Otherwise, create a new ISBNLinkedList, append the ISBN, and insert it into the hash table.

When a book is removed:

- Remove its ISBN from the author's list.
- If the list is empty, delete the author key from the hash table.

## 10. Library service design (`library_system.py`)

### 10.1 Class fields

```python
class LibrarySystem:
    MAX_BOOKS = 200
    MAX_MEMBERS = 50
    MAX_BORROWED_PER_MEMBER = 5

    def __init__(self):
        self.books = AVLTree()
        self.title_index = HashTable()
        self.author_index = HashTable()
        self.members = HashTable()
```

Names can vary, but keep the four structures visible and easy to explain.

### 10.2 Public method contracts

| Method | Input | Success result | Failure result |
|---|---|---|---|
| `add_book(book)` | Book | success indicator/message | duplicate/invalid/capacity error |
| `add_member(member)` | Member | success indicator/message | duplicate/invalid/capacity error |
| `search_by_isbn(isbn)` | ISBN | Book or `None` | `None` if missing |
| `search_by_title(title)` | exact title | Book or `None` | `None` if missing |
| `search_by_author(author)` | exact author | list of Books | empty list if missing |
| `borrow_book(member_id, isbn)` | member ID, ISBN | success result | clear failure result/error |
| `return_book(member_id, isbn)` | member ID, ISBN | success result | clear failure result/error |
| `remove_book(isbn)` | ISBN | removed Book/success | reject if missing or copies borrowed |

Choose one consistent error strategy: either custom exceptions or result objects/tuples. For a beginner-friendly CLI, custom domain exceptions are clear, but do not mix arbitrary return values and exceptions without documenting the conventions.

### 10.3 Add book algorithm

Pseudocode:

```text
ADD_BOOK(book):
    validate ISBN and book fields
    if current book count is 200:
        reject
    if ISBN already exists in AVL:
        reject

    normalized_title = normalize(book.title)
    normalized_author = normalize(book.author)

    if normalized_title already exists in title index:
        reject under the chosen unique-title policy

    create/prepare author ISBN list if needed

    insert ISBN -> Book into AVL
    insert normalized_title -> ISBN into title index
    append ISBN to normalized_author's ISBN list

    if a later step fails:
        rollback any earlier successful insertion
```

For a small in-memory assignment, prevalidate all expected failure conditions before mutating structures. Still use rollback or a carefully ordered update so an unexpected failure cannot leave indexes inconsistent.

### 10.4 Add member algorithm

```text
ADD_MEMBER(member):
    validate member ID and name
    if member count is 50:
        reject
    if member ID already exists:
        reject
    ensure borrowed_books is a fresh empty/list value
    insert member ID -> Member into member hash table
```

### 10.5 Search by ISBN

```text
SEARCH_BY_ISBN(isbn):
    return AVL.search(isbn)
```

Expected complexity: O(log n).

### 10.6 Search by title

```text
SEARCH_BY_TITLE(title):
    key = normalize_text(title)
    isbn = title_index.search(key)
    if isbn is None:
        return None
    return AVL.search(isbn)
```

Average expected complexity: O(1) title lookup + O(log n) AVL lookup = O(log n).

This two-step design is explicitly illustrated in the assignment. Do not return a Book object directly from the title hash table.

### 10.7 Search by author

```text
SEARCH_BY_AUTHOR(author):
    key = normalize_text(author)
    isbn_list = author_index.search(key)
    if isbn_list is None:
        return []

    results = []
    for isbn in isbn_list:
        book = AVL.search(isbn)
        if book is not None:
            results.append(book)
    return results
```

If the author has `k` books, expected time is O(1 + k log n), assuming average-case hash lookup and AVL lookups for each ISBN.

### 10.8 Borrow book algorithm

Recommended validation order:

```text
BORROW_BOOK(member_id, isbn):
    member = members.search(member_id)
    if member is missing: reject

    book = AVL.search(isbn)
    if book is missing: reject

    if book.available_copies <= 0: reject
    if len(member.borrowed_books) >= 5: reject
    if isbn already appears in member.borrowed_books: reject under recommended policy

    # All checks succeeded; now mutate both records.
    book.available_copies -= 1
    member.borrowed_books.append(isbn)
    return success
```

Do not decrement availability before checking the member limit. A failed borrow must not partially update either object.

### 10.9 Return book algorithm

```text
RETURN_BOOK(member_id, isbn):
    member = members.search(member_id)
    if member is missing: reject

    book = AVL.search(isbn)
    if book is missing: reject

    if isbn is not in member.borrowed_books: reject
    if book.available_copies >= book.total_copies: reject as inconsistent state

    remove one matching ISBN from member.borrowed_books
    book.available_copies += 1
    return success
```

The member list has at most five entries, so membership/removal in that list is bounded by a small constant. The AVL lookup dominates the operation: O(log n).

### 10.10 Coordinated book removal

The PDF requires deletion methods in the structures, and a service-level removal is strongly recommended.

```text
REMOVE_BOOK(isbn):
    book = AVL.search(isbn)
    if book is missing: reject
    if book.available_copies != book.total_copies:
        reject because one or more copies are borrowed

    normalized_title = normalize(book.title)
    normalized_author = normalize(book.author)

    delete ISBN from AVL
    delete normalized_title from title index
    remove ISBN from author's ISBN linked list
    if author's ISBN list is empty:
        delete author key from author index
```

Do not permit a book to be removed while members have borrowed copies. The assignment does not specify the behavior for this situation; this is a recommended integrity rule.

## 11. Optional reporting operations

Implement these after the required operations are stable:

### 11.1 All books sorted by ISBN

Use AVL inorder traversal. Complexity O(n).

### 11.2 All available books

Use AVL inorder traversal and include books with `available_copies > 0`. Complexity O(n).

### 11.3 Books by author

Reuse `search_by_author(author)`. Do not separately scan the full catalogue.

### 11.4 Books borrowed by a member

Look up the member in the member hash table, then resolve each ISBN in `borrowed_books` through the AVL tree. Since there are at most five items, there are at most five AVL searches.

## 12. Optional CSV import

The assignment's optional CSV format is:

```csv
ISBN,Title,Author,Year,Category,TotalCopies
9780134685991,Effective Python,Brett Slatkin,2019,Programming,3
9780132350884,Clean Code,Robert Martin,2008,Programming,5
```

Recommended loader responsibilities:

1. Open using Python's `csv` module.
2. Use `csv.DictReader`.
3. Read each row and convert `Year` and `TotalCopies` to integers.
4. Create a `Book` with `available_copies = total_copies`.
5. Call `LibrarySystem.add_book(book)` so all three book structures are updated together.
6. Report invalid rows clearly; do not silently skip them without reporting.

Do not insert CSV rows directly into only the AVL tree. Always use the service method so the indexes remain synchronized.

File I/O is optional according to the assignment; hardcoded sample data is acceptable.

## 13. CLI design (`main.py`)

The CLI is a thin user-interface layer. It should call `LibrarySystem` methods and format their results. It should not contain AVL or hash-table algorithms.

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
10. List borrowed books for a member (optional)
11. Remove book (recommended)
0. Exit
```

CLI requirements:

- Re-display the menu after each operation.
- Validate numeric input for year/copy counts/menu choice.
- Handle empty strings and invalid input without crashing.
- Show complete book details after a successful search.
- Show all books returned by an author search.
- Print useful failure messages, not Python tracebacks, for expected user mistakes.
- Keep the program exit path clean.

## 14. Error-handling policy

Use predictable, documented errors. Possible custom exceptions:

```python
class LibraryError(Exception):
    pass

class DuplicateISBNError(LibraryError):
    pass

class DuplicateTitleError(LibraryError):
    pass

class DuplicateMemberError(LibraryError):
    pass

class BookNotFoundError(LibraryError):
    pass

class MemberNotFoundError(LibraryError):
    pass

class BookUnavailableError(LibraryError):
    pass

class BorrowLimitExceededError(LibraryError):
    pass
```

This hierarchy is optional. A simpler set of `ValueError`/`KeyError` exceptions is acceptable if used consistently. The important point is that failed operations must not corrupt the data structures.

## 15. Complexity analysis

Let:

- `n` = number of books in the AVL tree.
- `k` = number of books associated with a queried author.
- `m` = number of members.

| Operation | Main structures | Expected complexity |
|---|---|---:|
| Add book | AVL + title hash + author hash/list | O(log n) expected overall, excluding resize events |
| Search by ISBN | AVL | O(log n) |
| Search by title | title hash + AVL | O(log n) average overall |
| Search by author | author hash + ISBN list + AVL | O(1 + k log n) average |
| Add member | member hash | O(1) average |
| Find member | member hash | O(1) average |
| Borrow | member hash + AVL + bounded list | O(log n) average |
| Return | member hash + AVL + bounded list | O(log n) average |
| Remove book | AVL + two indexes | O(log n) expected overall, excluding resize events |
| List sorted books | AVL inorder | O(n) |
| List available books | AVL inorder + filter | O(n) |

Hash-table complexities are average-case; worst-case can be O(n) if many keys collide. Resizing may require O(n) work during a resize, while retaining expected amortized O(1) hash operations.

For author search, linked-list traversal itself is O(k); retrieving the full records performs k AVL searches, so O(k + k log n) simplifies to O(k log n) for nontrivial n, or can be written O(1 + k log n) including the initial average hash lookup.

## 16. Test plan

Use Python's `unittest` (standard library) or `pytest`. Keep tests separate from application code.

### 16.1 AVL tests

| Test | Expected result |
|---|---|
| Empty tree search | `None` |
| Insert one book | Search returns that book |
| Insert sorted ISBNs | Tree remains balanced |
| LL sequence | Correct right rotation and root |
| RR sequence | Correct left rotation and root |
| LR sequence | Correct double rotation and root |
| RL sequence | Correct double rotation and root |
| Inorder traversal | Sorted ISBN values |
| Delete leaf | Node removed, invariants hold |
| Delete one-child node | Node removed, invariants hold |
| Delete two-child node | Successor/predecessor replacement works |
| Delete root | New root is valid |
| Delete missing ISBN | No corruption |
| Duplicate ISBN | Rejected |

### 16.2 Hash-table tests

- Insert/search/update/delete.
- Missing-key search and delete.
- Duplicate insertion rejected.
- Force multiple keys into the same bucket.
- Verify all collided keys can still be found.
- Delete head, middle, and tail collision-chain nodes.
- Verify size tracking.
- If resizing is implemented, insert enough keys to trigger resize and verify every key remains searchable.

### 16.3 Author linked-list tests

- Append one ISBN.
- Append several ISBNs.
- Verify traversal order.
- Reject or ignore a duplicate ISBN.
- Remove head, middle, tail, and missing ISBN.
- Verify empty-list behavior.

### 16.4 Integration tests

- Add a book; verify AVL, title index, and author index all contain it.
- Search a book by ISBN, title, and author.
- Normalize case and repeated whitespace in title/author queries.
- Search missing ISBN/title/author.
- Add and find members.
- Reject duplicate ISBN/title/member ID according to selected policy.
- Enforce book/member capacities.

### 16.5 Borrow/return tests

- Successful borrow decrements availability and adds ISBN to member list.
- Unavailable book is rejected with no state change.
- Missing member/book is rejected with no state change.
- Sixth borrowing attempt is rejected.
- Same ISBN borrowed twice by the same member is rejected under the recommended policy.
- Successful return removes ISBN and increases availability.
- Returning an ISBN not borrowed by that member is rejected.
- Available copies never exceed total copies or fall below zero.

### 16.6 Required data-volume test

Create at least:

- 50 distinct Book records (the project can support up to 200).
- 20 distinct Member records (the project can support up to 50).

Run searches, borrowing, and returning against this sample dataset. The assignment says to test with at least 50 books and 20 members; include a clear test or demo seed routine that makes this verifiable.

## 17. Suggested milestones for a one-week schedule

The assignment is titled a one-week project. The schedule below is a suggested work breakdown, not an additional instructor requirement.

| Milestone | Work | Completion evidence |
|---|---|---|
| 1 | Models, normalization, validation | Book/Member tests pass |
| 2 | AVL implementation | All rotations, deletion, inorder, invariant tests pass |
| 3 | Hash table and author ISBN list | Collision and linked-list tests pass |
| 4 | Library integration | Add/member/search integration tests pass |
| 5 | Borrow/return/removal | Edge-case and consistency tests pass |
| 6 | CLI, sample data, optional reports | Complete demonstration flow works |
| 7 | README, report, screenshots, demo | All deliverables are ready |

If working in a team of 2–3, one possible division is:

- Member A: AVL tree and AVL tests.
- Member B: hash table, author ISBN linked list, and their tests.
- Member C: data models, library integration, CLI, and integration tests.

All team members should review the integrated code and understand the complete system. The README must state actual individual contributions. The assignment says code must be each team's own work and external resources must be cited.

## 18. README contents

The README should include:

1. Project title and summary.
2. Assignment/course context.
3. Features.
4. Data-structure architecture.
5. Folder structure.
6. Python version and setup instructions.
7. How to run the CLI.
8. How to run tests.
9. Sample credentials are not needed; do not invent authentication.
10. Data and capacity limits.
11. Implementation policies/assumptions (unique title, duplicate borrow policy, deletion rule, hash-table sizing).
12. Time-complexity table.
13. Screenshots or demo instructions.
14. Team member names and actual individual contributions.
15. References used.

## 19. Project report outline from the assignment

Prepare the PDF report using TeXstudio. Use the following required sections:

1. **Introduction and project objectives** — explain the library problem and the system's goals.
2. **Data Structures Integration** — describe the AVL tree, title hash table, author hash table, author ISBN linked list, member hash table, and how they cooperate.
3. **Implementation of operations, algorithms and time complexity analysis** — explain rotations, chaining, search flows, borrowing, returning, and complexity.
4. **Testing, results, and screenshots** — show tests for 50 books/20 members, edge cases, and actual results.
5. **Challenges faced and their solutions** — report genuine development issues and how the team resolved them.
6. **Individual contributions of team members** — accurately record each person's work.
7. **Conclusion and references** — summarize outcomes and cite external material.

Do not invent test results, screenshots, contribution claims, or performance measurements. Include only evidence produced by the actual project.

## 20. Five-minute demo plan

The demo must be no longer than five minutes. Suggested run-of-show:

| Time | Demonstration |
|---|---|
| 0:00–0:30 | Introduce the project and show the main menu |
| 0:30–1:15 | Add a book and a member |
| 1:15–2:15 | Search the book by ISBN, title, and author |
| 2:15–3:30 | Borrow a book; show availability and member list changing |
| 3:30–4:15 | Return the book; show both records restored |
| 4:15–5:00 | Show one edge case and optional sorted/available report |

Keep the demo focused on the DSA behavior. Avoid spending most of the five minutes on menus or styling.

## 21. Implementation policies and unresolved brief details

The following items are not fully specified in the assignment PDF. Use the defaults below unless the instructor provides another rule. Record the chosen policy in README and the report.

| Topic | Recommended policy | Reason |
|---|---|---|
| Duplicate ISBN | Reject | ISBN is the AVL key and should be unique |
| Duplicate normalized title | Reject initially | The specified title index maps one title to one ISBN |
| Same member borrowing same ISBN twice | Reject | Avoid duplicate ISBNs in the simple borrowed list |
| Book removal while copies are borrowed | Reject | Prevent dangling member records |
| Total vs available copies | Store both | Needed to maintain stock bounds and support returns |
| Capacity overflow | Reject new record | Matches stated 200-book/50-member capacity |
| Title/author search | Exact normalized match | Matches the assignment's exact title requirement and author-key model |
| Hash table resizing | Add after core collision logic works | Resizing policy is not specified; correctness comes first |

If duplicate titles are allowed by the instructor, the title index must be redesigned to map a normalized title to a collection of ISBNs. That is a deviation from the PDF's specified singular `title -> ISBN` mapping; document and justify it before implementation.

## 22. Definition of done

Do not label the project complete until:

- [ ] The AVL tree is implemented from scratch and passes rotation/deletion/invariant tests.
- [ ] The hash table is implemented from scratch using separate chaining.
- [ ] The title index stores only ISBN strings.
- [ ] The author index maps an author to a singly linked list of ISBNs.
- [ ] The member database is a hash table.
- [ ] Each member uses a Python list for borrowed ISBNs and the five-book cap is enforced.
- [ ] Search-by-title and search-by-author retrieve full Book objects through the AVL tree.
- [ ] Borrowing and returning update both the Book and Member records correctly.
- [ ] Failed operations leave state unchanged.
- [ ] Indexes remain synchronized after add/remove operations.
- [ ] Capacity and input validation work.
- [ ] Tests cover required edge cases and at least 50 books/20 members.
- [ ] The CLI supports the compulsory demonstration sequence.
- [ ] README and report state assumptions accurately.
- [ ] The five-minute demo is rehearsed and within the limit.

---

**Implementation principle:** Build the data structures first, prove them with tests, and only then connect them through `LibrarySystem` and the CLI. The instructor should be able to trace every search and explain which data structure performs each part of the operation.
