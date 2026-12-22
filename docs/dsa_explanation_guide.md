# DSA Explanation Guide — UET Library Management System

This guide explains every data structure and core design decision in plain English so you can walk an instructor through the code confidently.

---

## Phase 1: Domain Models, ISBN-13, and Text Normalization

### 1. `Book` and `Member` Models (`backend/app/models.py`)

- **What they are:** Simple Python `@dataclass` objects that hold the information for one book or one library member.
- **`Book` fields:** `isbn`, `title`, `author`, `year`, `category`, `total_copies`, and `available_copies`.
  - When a new book is created, `available_copies` defaults to `total_copies`.
  - The invariant `0 <= available_copies <= total_copies` is checked immediately in `__post_init__`.
- **`Member` fields:** `member_id`, `name`, `member_type` (default `"student"`), and `borrowed_books` (a standard Python `list[str]` of borrowed ISBNs, capped at 5).
  - `borrowed_books` uses `field(default_factory=list)` so every member gets their own independent list.

### 2. Why Models Are Separate from Data Structures

- A **model** (`Book`, `Member`) describes *what a single record looks like*.
- A **data structure** (`AVLTree`, `HashTable`, `ISBNLinkedList`) describes *how many records are organized, searched, inserted, and deleted efficiently*.
- Keeping them separate means `AVLTree` and `HashTable` stay focused on algorithms, while `Book` and `Member` stay focused on valid data.

### 3. Why ISBN Is Stored as a 13-Digit String

- An ISBN-13 (such as `"9780132350884"` or `"0123456789012"`) is an identifier, not a number we do arithmetic on.
- Storing it as a **string** preserves leading zeroes (if any) and guarantees fixed-width 13-character lexicographic ordering, which matches numeric ordering in the AVL tree.

### 4. Text Normalization (`backend/app/dsa/normalization.py`)

- Users might type `"  Clean   Code "` or `"clean code"`.
- `normalize_text()` strips outer spaces, converts to lowercase, and collapses repeated internal whitespace into a single space (`"clean code"`).
- We normalize keys **only when indexing or searching** in the title and author hash tables, while keeping the original capitalization inside `Book.title` and `Book.author` for display.


---

## Phase 2: Custom AVL Tree (`backend/app/dsa/avl_tree.py`)

### 1. What Is a Binary Search Tree (BST) Property?

- Every node stores a 13-digit `isbn` key and the complete `Book` object.
- All ISBNs in a node's **left subtree** are strictly smaller (`<`) than the node's ISBN.
- All ISBNs in a node's **right subtree** are strictly larger (`>`) than the node's ISBN.

### 2. Height and Balance Factor

- **Height:** `1 + max(height(left), height(right))`. A `None` child has height `0`, and a leaf node has height `1`.
- **Balance Factor:** `height(left) - height(right)`.
  - `+1`, `0`, or `-1`: the node is balanced.
  - `> +1`: the node is **left-heavy** (needs rebalancing).
  - `< -1`: the node is **right-heavy** (needs rebalancing).

### 3. The Four Rotation Cases

- **LL (Left-Left):** `balance > 1` and left child is not right-heavy -> **Right rotation** around the unbalanced node.
- **RR (Right-Right):** `balance < -1` and right child is not left-heavy -> **Left rotation** around the unbalanced node.
- **LR (Left-Right):** `balance > 1` and left child is right-heavy -> **Left rotation** on left child, then **Right rotation** on the node.
- **RL (Right-Left):** `balance < -1` and right child is left-heavy -> **Right rotation** on right child, then **Left rotation** on the node.

### 4. Insertion, Search, Deletion, and Inorder Traversal

- **Search (`O(log n)`):** Start at `root` and branch left or right until matched or `None`.
- **Insert (`O(log n)`):** Insert at the BST leaf position, then unwind recursion to update heights and rebalance.
- **Delete (`O(log n)`):**
  - 0 or 1 child: replace node with its child (or `None`).
  - 2 children: copy the **inorder successor** (smallest node in the right subtree) into the node, then delete the successor from the right subtree and rebalance upward.
- **Inorder Traversal (`O(n)`):** Visit `left -> node -> right`, producing all books in ascending ISBN order.


---

## Phase 3: Custom Hash Table & Linked Lists (`hash_table.py`, `linked_list.py`)

### 1. Hash Function and Buckets

- `HashTable` uses an internal Python `list` of bucket heads (`_buckets`), **not** a Python `dict`.
- `_hash(key)` computes a **polynomial rolling hash**:
  - `hash_value = (hash_value * 31 + ord(character)) % capacity`
  - Every character contributes to the index, spreading similar strings across different buckets.

### 2. Collisions and Separate Chaining

- A **collision** occurs when two different keys hash to the same bucket index.
- Each bucket holds the head of a linked list of `BucketChainNode(key, value, next)` nodes (**separate chaining**).
- When deleting a key from a bucket chain, we track `previous_node` and `current_node` so we can unlink the **head**, **middle**, or **tail** node without losing the rest of the chain.

### 3. Load Factor and Resizing

- **Load factor** = `size / capacity`.
- When `size / capacity > 0.75`, `_resize()` allocates a new bucket array of the next prime size `>= 2 * capacity + 1` and rehashes every node into its new bucket. This keeps average-case lookup, insertion, and deletion at **O(1)**.

### 4. Two Distinct Linked-List Roles

1. **`BucketChainNode`:** Resolves hash-table collisions inside `title_index`, `author_index`, and `members`.
2. **`AuthorISBNNode` / `ISBNLinkedList`:** Stores the list of ISBN strings for a single author inside `author_index[normalized_author]`. It keeps `head` and `tail` pointers so appending a new ISBN is O(1) once uniqueness is checked.


---

## Phase 4: `LibrarySystem` Integration (`backend/app/library_system.py`)

### 1. How the Four Structures Work Together

```text
search_by_isbn(isbn)
  └─> AVLTree.search(isbn) ─────────────────────────> Book

search_by_title(title)
  └─> normalize_text(title)
  └─> title_index.search(norm_title) ──> isbn
  └─> AVLTree.search(isbn) ─────────────────────────> Book

search_by_author(author)
  └─> normalize_text(author)
  └─> author_index.search(norm_author) ──> ISBNLinkedList
  └─> for each isbn: AVLTree.search(isbn) ──────────> list[Book]
```

### 2. Why Title and Author Indexes Store ISBNs Instead of `Book` Objects

- If we stored full `Book` copies in all three structures, borrowing a book would require updating three separate objects, risking stale `available_copies` counts.
- By storing `Book` **only** in the `AVLTree` and storing ISBN strings in `title_index` and `author_index`, every borrow/return updates a single authoritative `Book` object.
