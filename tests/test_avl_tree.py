"""Unit tests for the custom AVL tree implementation."""

from __future__ import annotations

import unittest

from avl_tree import AVLNode, AVLTree
from models import Book, DuplicateISBNError


def make_book(isbn_suffix: int, title: str | None = None) -> Book:
    """Create a valid Book instance with a deterministic 13-digit ISBN."""
    isbn = f"978000000{isbn_suffix:04d}"
    return Book(
        isbn=isbn,
        title=title or f"Book {isbn_suffix}",
        author=f"Author {isbn_suffix}",
        year=2020,
        category="CS",
        total_copies=3,
    )


def assert_avl_invariants(test_case: unittest.TestCase, tree: AVLTree) -> None:
    """Recursively verify BST ordering, stored heights, and AVL balance factors."""

    def check(node: AVLNode | None, low: str | None, high: str | None) -> tuple[int, int]:
        if node is None:
            return 0, 0

        if low is not None:
            test_case.assertGreater(node.isbn, low)
        if high is not None:
            test_case.assertLess(node.isbn, high)
        test_case.assertEqual(node.isbn, node.book.isbn)

        left_height, left_count = check(node.left, low, node.isbn)
        right_height, right_count = check(node.right, node.isbn, high)

        expected_height = 1 + max(left_height, right_height)
        test_case.assertEqual(node.height, expected_height)
        test_case.assertIn(left_height - right_height, (-1, 0, 1))
        return expected_height, 1 + left_count + right_count

    _, total_nodes = check(tree.root, None, None)
    test_case.assertEqual(len(tree), total_nodes)


class TestAVLTree(unittest.TestCase):
    def test_empty_tree_search_and_delete(self) -> None:
        tree = AVLTree()
        self.assertEqual(len(tree), 0)
        self.assertIsNone(tree.search("9780000000001"))
        self.assertIsNone(tree.delete("9780000000001"))
        self.assertEqual(tree.inorder_traversal(), [])
        assert_avl_invariants(self, tree)

    def test_insert_single_and_search(self) -> None:
        tree = AVLTree()
        book = make_book(1)
        tree.insert(book.isbn, book)
        self.assertEqual(len(tree), 1)
        self.assertEqual(tree.search(book.isbn), book)
        self.assertIsNone(tree.search("9780000009999"))
        assert_avl_invariants(self, tree)

    def test_reject_duplicate_isbn(self) -> None:
        tree = AVLTree()
        book = make_book(10)
        tree.insert(book.isbn, book)
        with self.assertRaises(DuplicateISBNError):
            tree.insert(book.isbn, make_book(10, title="Duplicate"))
        self.assertEqual(len(tree), 1)
        assert_avl_invariants(self, tree)

    def test_ll_rotation(self) -> None:
        tree = AVLTree()
        for suffix in (30, 20, 10):
            b = make_book(suffix)
            tree.insert(b.isbn, b)
            assert_avl_invariants(self, tree)

        self.assertIsNotNone(tree.root)
        self.assertEqual(tree.root.isbn, make_book(20).isbn)
        self.assertEqual(tree.root.left.isbn, make_book(10).isbn)
        self.assertEqual(tree.root.right.isbn, make_book(30).isbn)

    def test_rr_rotation(self) -> None:
        tree = AVLTree()
        for suffix in (10, 20, 30):
            b = make_book(suffix)
            tree.insert(b.isbn, b)
            assert_avl_invariants(self, tree)

        self.assertIsNotNone(tree.root)
        self.assertEqual(tree.root.isbn, make_book(20).isbn)
        self.assertEqual(tree.root.left.isbn, make_book(10).isbn)
        self.assertEqual(tree.root.right.isbn, make_book(30).isbn)

    def test_lr_rotation(self) -> None:
        tree = AVLTree()
        for suffix in (30, 10, 20):
            b = make_book(suffix)
            tree.insert(b.isbn, b)
            assert_avl_invariants(self, tree)

        self.assertIsNotNone(tree.root)
        self.assertEqual(tree.root.isbn, make_book(20).isbn)
        self.assertEqual(tree.root.left.isbn, make_book(10).isbn)
        self.assertEqual(tree.root.right.isbn, make_book(30).isbn)

    def test_rl_rotation(self) -> None:
        tree = AVLTree()
        for suffix in (10, 30, 20):
            b = make_book(suffix)
            tree.insert(b.isbn, b)
            assert_avl_invariants(self, tree)

        self.assertIsNotNone(tree.root)
        self.assertEqual(tree.root.isbn, make_book(20).isbn)
        self.assertEqual(tree.root.left.isbn, make_book(10).isbn)
        self.assertEqual(tree.root.right.isbn, make_book(30).isbn)

    def test_sorted_insertions_and_inorder_traversal(self) -> None:
        tree = AVLTree()
        suffixes = list(range(1, 32))
        for suffix in suffixes:
            b = make_book(suffix)
            tree.insert(b.isbn, b)
            assert_avl_invariants(self, tree)

        isbns = [b.isbn for b in tree.inorder_traversal()]
        self.assertEqual(isbns, [make_book(s).isbn for s in suffixes])
        # Height of 31-node AVL tree is at most ~5-6, never 31.
        self.assertLessEqual(tree.root.height, 6)

    def test_delete_leaf_one_child_two_children_and_root(self) -> None:
        tree = AVLTree()
        for suffix in (50, 30, 70, 20, 40, 60, 80, 65):
            b = make_book(suffix)
            tree.insert(b.isbn, b)
            assert_avl_invariants(self, tree)

        # Delete leaf (20)
        removed = tree.delete(make_book(20).isbn)
        self.assertIsNotNone(removed)
        self.assertIsNone(tree.search(make_book(20).isbn))
        assert_avl_invariants(self, tree)

        # Delete one-child node (60 has right child 65)
        removed = tree.delete(make_book(60).isbn)
        self.assertIsNotNone(removed)
        self.assertIsNone(tree.search(make_book(60).isbn))
        assert_avl_invariants(self, tree)

        # Delete two-child node (70)
        removed = tree.delete(make_book(70).isbn)
        self.assertIsNotNone(removed)
        self.assertIsNone(tree.search(make_book(70).isbn))
        assert_avl_invariants(self, tree)

        # Delete current root
        root_isbn = tree.root.isbn
        removed = tree.delete(root_isbn)
        self.assertIsNotNone(removed)
        self.assertIsNone(tree.search(root_isbn))
        assert_avl_invariants(self, tree)

        # Delete missing ISBN
        self.assertIsNone(tree.delete("9780000009999"))
        assert_avl_invariants(self, tree)

    def test_delete_all_nodes_keeps_invariants(self) -> None:
        tree = AVLTree()
        suffixes = [15, 3, 22, 8, 19, 1, 27, 12, 5, 30, 17, 25]
        for s in suffixes:
            b = make_book(s)
            tree.insert(b.isbn, b)
        assert_avl_invariants(self, tree)

        for s in suffixes:
            removed = tree.delete(make_book(s).isbn)
            self.assertIsNotNone(removed)
            assert_avl_invariants(self, tree)

        self.assertEqual(len(tree), 0)
        self.assertIsNone(tree.root)


if __name__ == "__main__":
    unittest.main()
