"""Custom self-balancing AVL tree for storing the library book catalogue."""

from __future__ import annotations

from app.models import Book, DuplicateISBNError


class AVLNode:
    """A single node in the AVL tree keyed by a 13-digit ISBN string."""

    def __init__(self, isbn: str, book: Book) -> None:
        self.isbn: str = isbn
        self.book: Book = book
        self.left: AVLNode | None = None
        self.right: AVLNode | None = None
        # A newly created leaf node has height 1; None children have height 0.
        self.height: int = 1


class AVLTree:
    """Custom self-balancing AVL tree mapping 13-digit ISBN strings to Book objects."""

    def __init__(self) -> None:
        self.root: AVLNode | None = None
        self._size: int = 0

    def __len__(self) -> int:
        """Return the number of books currently stored in the tree.

        Inputs:
            None.
        Returns:
            Integer count of nodes in the AVL tree.
        Steps:
            1. Return the maintained _size counter.
        Time Complexity:
            O(1).
        """
        return self._size

    @staticmethod
    def _height(node: AVLNode | None) -> int:
        return node.height if node is not None else 0

    def _update_height(self, node: AVLNode) -> None:
        node.height = 1 + max(self._height(node.left), self._height(node.right))

    def _balance_factor(self, node: AVLNode | None) -> int:
        if node is None:
            return 0
        # Positive means left-heavy; negative means right-heavy.
        return self._height(node.left) - self._height(node.right)

    def _rotate_right(self, unbalanced_node: AVLNode) -> AVLNode:
        """Rotate subtree right around unbalanced_node to fix a left-heavy imbalance."""
        new_root = unbalanced_node.left
        assert new_root is not None
        moved_subtree = new_root.right

        # Promote new_root and attach unbalanced_node as its right child.
        new_root.right = unbalanced_node
        unbalanced_node.left = moved_subtree

        # Update heights bottom-up because unbalanced_node is now below new_root.
        self._update_height(unbalanced_node)
        self._update_height(new_root)
        return new_root

    def _rotate_left(self, unbalanced_node: AVLNode) -> AVLNode:
        """Rotate subtree left around unbalanced_node to fix a right-heavy imbalance."""
        new_root = unbalanced_node.right
        assert new_root is not None
        moved_subtree = new_root.left

        # Promote new_root and attach unbalanced_node as its left child.
        new_root.left = unbalanced_node
        unbalanced_node.right = moved_subtree

        # Update heights bottom-up because unbalanced_node is now below new_root.
        self._update_height(unbalanced_node)
        self._update_height(new_root)
        return new_root

    def _rebalance(self, node: AVLNode) -> AVLNode:
        """Recalculate height and apply LL, LR, RR, or RL rotations if unbalanced."""
        self._update_height(node)
        balance = self._balance_factor(node)

        # Left-heavy: balance > 1
        if balance > 1:
            assert node.left is not None
            # LR case: left child is right-heavy, so rotate left child left first.
            if self._balance_factor(node.left) < 0:
                node.left = self._rotate_left(node.left)
            # LL case (or second step of LR): rotate right around node.
            return self._rotate_right(node)

        # Right-heavy: balance < -1
        if balance < -1:
            assert node.right is not None
            # RL case: right child is left-heavy, so rotate right child right first.
            if self._balance_factor(node.right) > 0:
                node.right = self._rotate_right(node.right)
            # RR case (or second step of RL): rotate left around node.
            return self._rotate_left(node)

        return node

    def insert(self, isbn: str, book: Book) -> None:
        """Insert a Book into the AVL tree keyed by its 13-digit ISBN.

        Inputs:
            isbn: Unique 13-digit ISBN string key.
            book: Complete Book object to store.
        Returns:
            None. Raises DuplicateISBNError if isbn already exists.
        Steps:
            1. Recursively descend left/right using BST ordering on isbn.
            2. Create a new AVLNode at the empty leaf position.
            3. On the way back up, update heights and rebalance any ancestor
               whose balance factor leaves {-1, 0, 1}.
        Time Complexity:
            O(log n) worst and average case, where n is the number of books.
        """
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
        """Search for a Book by its 13-digit ISBN.

        Inputs:
            isbn: 13-digit ISBN string to locate.
        Returns:
            The matching Book object if found, or None if absent.
        Steps:
            1. Start at self.root.
            2. Compare target isbn with current_node.isbn and branch left or right.
            3. Return current_node.book when matched, or None at a null pointer.
        Time Complexity:
            O(log n) worst and average case.
        """
        current_node = self.root
        while current_node is not None:
            if isbn < current_node.isbn:
                current_node = current_node.left
            elif isbn > current_node.isbn:
                current_node = current_node.right
            else:
                return current_node.book
        return None

    def delete(self, isbn: str) -> Book | None:
        """Delete the Book with the given ISBN and rebalance the tree.

        Inputs:
            isbn: 13-digit ISBN string of the book to remove.
        Returns:
            The removed Book object, or None if no matching ISBN exists.
        Steps:
            1. Recursively locate the target node.
            2. Handle 0-child, 1-child, or 2-child (inorder successor) removal.
            3. Unwind recursion, updating heights and rebalancing ancestors.
        Time Complexity:
            O(log n) worst and average case.
        """
        self.root, removed_book = self._delete(self.root, isbn)
        if removed_book is not None:
            self._size -= 1
        return removed_book

    def _delete(
        self, node: AVLNode | None, isbn: str
    ) -> tuple[AVLNode | None, Book | None]:
        if node is None:
            return None, None

        if isbn < node.isbn:
            node.left, removed_book = self._delete(node.left, isbn)
        elif isbn > node.isbn:
            node.right, removed_book = self._delete(node.right, isbn)
        else:
            removed_book = node.book
            # Case 1 & 2: zero or one child.
            if node.left is None:
                return node.right, removed_book
            if node.right is None:
                return node.left, removed_book

            # Case 3: two children — replace with smallest node in right subtree.
            successor = self._min_value_node(node.right)
            node.isbn = successor.isbn
            node.book = successor.book
            node.right, _ = self._delete(node.right, successor.isbn)

        if removed_book is None:
            return node, None

        return self._rebalance(node), removed_book

    @staticmethod
    def _min_value_node(node: AVLNode) -> AVLNode:
        current_node = node
        while current_node.left is not None:
            current_node = current_node.left
        return current_node

    def inorder_traversal(self) -> list[Book]:
        """Return all Book objects sorted in ascending ISBN order.

        Inputs:
            None.
        Returns:
            A Python list of Book objects ordered from smallest to largest ISBN.
        Steps:
            1. Visit left subtree.
            2. Append current node's Book.
            3. Visit right subtree.
        Time Complexity:
            O(n), where n is the number of books in the tree.
        """
        result: list[Book] = []
        self._inorder(self.root, result)
        return result

    def _inorder(self, node: AVLNode | None, result: list[Book]) -> None:
        if node is None:
            return
        self._inorder(node.left, result)
        result.append(node.book)
        self._inorder(node.right, result)
