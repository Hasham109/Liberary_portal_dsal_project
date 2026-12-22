"""Custom self-balancing AVL tree for storing the library book catalogue."""

from __future__ import annotations

from models import Book, DuplicateISBNError


class AVLNode:
    """A single node in the AVL tree keyed by a 13-digit ISBN string."""

    def __init__(self, isbn: str, book: Book) -> None:
        self.isbn: str = isbn
        self.book: Book = book
        self.left: AVLNode | None = None
        self.right: AVLNode | None = None
        self.height: int = 1


class AVLTree:
    """Custom AVL tree mapping 13-digit ISBN strings to Book objects."""

    def __init__(self) -> None:
        self.root: AVLNode | None = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _height(node: AVLNode | None) -> int:
        return node.height if node is not None else 0

    def _update_height(self, node: AVLNode) -> None:
        node.height = 1 + max(self._height(node.left), self._height(node.right))

    def _balance_factor(self, node: AVLNode | None) -> int:
        if node is None:
            return 0
        return self._height(node.left) - self._height(node.right)

    def _rotate_right(self, y: AVLNode) -> AVLNode:
        """Perform a right rotation around node y and return the new subtree root."""
        x = y.left
        assert x is not None
        t2 = x.right

        x.right = y
        y.left = t2

        # Update heights bottom-up: y is now a child of x.
        self._update_height(y)
        self._update_height(x)
        return x

    def _rotate_left(self, x: AVLNode) -> AVLNode:
        """Perform a left rotation around node x and return the new subtree root."""
        y = x.right
        assert y is not None
        t2 = y.left

        y.left = x
        x.right = t2

        # Update heights bottom-up: x is now a child of y.
        self._update_height(x)
        self._update_height(y)
        return y

    def _rebalance(self, node: AVLNode) -> AVLNode:
        """Update node height and restore AVL balance if needed."""
        self._update_height(node)
        balance = self._balance_factor(node)

        # Left-heavy cases: LL and LR
        if balance > 1:
            assert node.left is not None
            if self._balance_factor(node.left) < 0:
                node.left = self._rotate_left(node.left)
            return self._rotate_right(node)

        # Right-heavy cases: RR and RL
        if balance < -1:
            assert node.right is not None
            if self._balance_factor(node.right) > 0:
                node.right = self._rotate_right(node.right)
            return self._rotate_left(node)

        return node

    def insert(self, isbn: str, book: Book) -> None:
        """Insert a book under its 13-digit ISBN. Raises DuplicateISBNError if present."""
        self.root = self._insert(self.root, isbn, book)
        self._size += 1

    def _insert(self, node: AVLNode | None, isbn: str, book: Book) -> AVLNode:
        if node is None:
            return AVLNode(isbn, book)

        if isbn < node.isbn:
            node.left = self._insert(node.left, isbn, book)
        elif isbn > node.isbn:
            node.right = self._insert(node.right, isbn, book)
        else:
            raise DuplicateISBNError(f"Book with ISBN '{isbn}' already exists.")

        return self._rebalance(node)

    def search(self, isbn: str) -> Book | None:
        """Return the Book matching isbn, or None if not found."""
        node = self._search(self.root, isbn)
        return node.book if node is not None else None

    def _search(self, node: AVLNode | None, isbn: str) -> AVLNode | None:
        while node is not None:
            if isbn < node.isbn:
                node = node.left
            elif isbn > node.isbn:
                node = node.right
            else:
                return node
        return None

    def delete(self, isbn: str) -> Book | None:
        """Delete the book with the given ISBN and return it, or None if absent."""
        self.root, removed = self._delete(self.root, isbn)
        if removed is not None:
            self._size -= 1
        return removed

    def _delete(self, node: AVLNode | None, isbn: str) -> tuple[AVLNode | None, Book | None]:
        if node is None:
            return None, None

        if isbn < node.isbn:
            node.left, removed = self._delete(node.left, isbn)
        elif isbn > node.isbn:
            node.right, removed = self._delete(node.right, isbn)
        else:
            removed = node.book
            # Case 1 & 2: zero or one child
            if node.left is None:
                return node.right, removed
            if node.right is None:
                return node.left, removed

            # Case 3: two children — replace with inorder successor from right subtree
            successor = self._min_value_node(node.right)
            node.isbn = successor.isbn
            node.book = successor.book
            node.right, _ = self._delete(node.right, successor.isbn)

        if removed is None:
            return node, None

        return self._rebalance(node), removed

    @staticmethod
    def _min_value_node(node: AVLNode) -> AVLNode:
        current = node
        while current.left is not None:
            current = current.left
        return current

    def inorder_traversal(self) -> list[Book]:
        """Return all Book objects in ascending ISBN order."""
        output: list[Book] = []
        self._inorder(self.root, output)
        return output

    def _inorder(self, node: AVLNode | None, output: list[Book]) -> None:
        if node is None:
            return
        self._inorder(node.left, output)
        output.append(node.book)
        self._inorder(node.right, output)
