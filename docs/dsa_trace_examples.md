# DSA Trace Examples — UET Library Management System

Use these small hand-worked examples to practice tracing each algorithm on paper or on a whiteboard during your demo.

---

## 1. AVL Tree Insertions and Rotations

For brevity, the examples below write only the last 2 digits of the ISBN (`10`, `20`, `30` representing `9780000000010`, etc.).

### A. LL Case (Right Rotation)
Insert `30`, `20`, `10`:
1. Insert `30` -> root `30` (h=1, bf=0).
2. Insert `20` -> `30.left = 20` (30: h=2, bf=+1).
3. Insert `10` -> `20.left = 10` (20: h=2, bf=+1; 30: h=3, bf=+2 -> **LL**).
4. **Right rotate around `30`:** `20` becomes root, `10` is `20.left`, `30` is `20.right`. All balance factors become `0`.

### B. RR Case (Left Rotation)
Insert `10`, `20`, `30`:
1. Insert `10`, `20`, `30` down the right spine -> `10` has `bf = -2` -> **RR**.
2. **Left rotate around `10`:** `20` becomes root, `10` is `20.left`, `30` is `20.right`.

### C. LR Case (Left Rotation + Right Rotation)
Insert `30`, `10`, `20`:
1. `30` (bf=+2), `30.left = 10` (bf=-1) -> **LR**.
2. **Step 1:** Left rotate `10` -> `20` becomes `30.left`, `10` becomes `20.left`.
3. **Step 2:** Right rotate `30` -> `20` becomes root, `10` is `20.left`, `30` is `20.right`.

### D. RL Case (Right Rotation + Left Rotation)
Insert `10`, `30`, `20`:
1. `10` (bf=-2), `10.right = 30` (bf=+1) -> **RL**.
2. **Step 1:** Right rotate `30` -> `20` becomes `10.right`, `30` becomes `20.right`.
3. **Step 2:** Left rotate `10` -> `20` becomes root, `10` is `20.left`, `30` is `20.right`.

---

## 2. AVL Tree Deletion (Two-Child Node)

Suppose tree has root `50`, left `30`, right `70`, and `70` has left `60` and right `80`.
Delete `50`:
1. `50` has two children, so find the **inorder successor** (smallest key in `50.right`): `60`.
2. Copy `60` into `50`'s node (`isbn` and `book`).
3. Recursively delete `60` from the right subtree (`70.left` becomes `None`).
4. Rebalance upward from `70` to the root.


---

## 3. Hash Collision with Separate Chaining

Suppose a test `HashTable` has `capacity = 3`:
- `"clean code"` hashes to bucket `1`.
- `"refactoring"` also hashes to bucket `1` (**collision**).

Bucket `1` becomes a chain:
```text
bucket[1] -> ("refactoring", "9780134757599") -> ("clean code", "9780132350884") -> None
```
- Searching `"clean code"` computes bucket `1`, checks `"refactoring"` (no match), moves to `next`, matches `"clean code"`, and returns `"9780132350884"`.
- Deleting `"refactoring"` (head) updates `bucket[1]` to point directly to `"clean code"`.

---

## 4. Author ISBN Singly Linked List

Suppose `"robert martin"` has two books:
1. `append("9780132350884")`: `head = tail = Node("9780132350884")`, `size = 1`.
2. `append("9780137081073")`: `tail.next = Node("9780137081073")`, `tail` moves to the new node, `size = 2`.
3. `remove("9780132350884")` (head): `head` advances to `Node("9780137081073")`, `size = 1`.
4. `remove("9780137081073")` (last item): `head = tail = None`, `size = 0`. In `LibrarySystem`, we then delete `"robert martin"` from `author_index`.


---

## 5. End-to-End Search, Borrow, and Return Trace

Suppose `"9780132350884"` (`"Clean Code"`, `"Robert Martin"`, `total_copies=3`) is added, and member `"2025-EE-064"` is registered:

1. **Title search (`"  CLEAN   code "`):**
   - `normalize_text("  CLEAN   code ")` -> `"clean code"`.
   - `title_index.search("clean code")` -> `"9780132350884"`.
   - `books.search("9780132350884")` -> returns the `Book` object.
2. **Borrow (`"2025-EE-064"`, `"9780132350884"`):**
   - `members.search("2025-EE-064")` -> finds `Member` (`borrowed_books = []`, length 0 < 5).
   - `books.search("9780132350884")` -> finds `Book` (`available_copies = 3 > 0`).
   - Mutate both: `available_copies` becomes `2`; `borrowed_books` becomes `["9780132350884"]`.
3. **Return (`"2025-EE-064"`, `"9780132350884"`):**
   - Verify `"9780132350884"` is in `borrowed_books` and `available_copies < total_copies`.
   - Mutate both: `borrowed_books` becomes `[]`; `available_copies` becomes `3`.
