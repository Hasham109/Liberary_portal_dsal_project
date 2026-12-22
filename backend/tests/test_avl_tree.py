"""Unit tests for the custom AVL tree implementation."""

from __future__ import annotations

import pytest

from app.dsa.avl_tree import AVLNode, AVLTree
from app.models import Book, DuplicateISBNError


def make_book(suffix: int, title: str | None = None) -> Book:
    return Book(
        isbn=f"978000000{suffix:04d}",
        title=title or f"Book {suffix}",
        author=f"Author {suffix}",
        year=2020,
        category="CS",
        total_copies=3,
    )


def assert_avl_invariants(tree: AVLTree) -> None:
    """Recursively verify BST ordering, stored heights, and balance factors in {-1, 0, 1}."""

    def check(node: AVLNode | None, low: str | None, high: str | None) -> tuple[int, int]:
        if node is None:
            return 0, 0

        if low is not None:
            assert node.isbn > low
        if high is not None:
            assert node.isbn < high
        assert node.isbn == node.book.isbn

        left_height, left_count = check(node.left, low, node.isbn)
        right_height, right_count = check(node.right, node.isbn, high)

        expected_height = 1 + max(left_height, right_height)
        assert node.height == expected_height
        assert (left_height - right_height) in (-1, 0, 1)
        return expected_height, 1 + left_count + right_count

    _, total_nodes = check(tree.root, None, None)
    assert len(tree) == total_nodes


def test_empty_tree_operations() -> None:
    tree = AVLTree()
    assert len(tree) == 0
    assert tree.search("9780000000001") is None
    assert tree.delete("9780000000001") is None
    assert tree.inorder_traversal() == []
    assert_avl_invariants(tree)


def test_insert_search_and_duplicate_rejection() -> None:
    tree = AVLTree()
    book = make_book(1)
    tree.insert(book.isbn, book)
    assert len(tree) == 1
    assert tree.search(book.isbn) == book
    assert tree.search("9780000009999") is None

    with pytest.raises(DuplicateISBNError):
        tree.insert(book.isbn, make_book(1, title="Duplicate"))
    assert len(tree) == 1
    assert_avl_invariants(tree)


def test_ll_rotation() -> None:
    tree = AVLTree()
    for suffix in (30, 20, 10):
        b = make_book(suffix)
        tree.insert(b.isbn, b)
        assert_avl_invariants(tree)

    assert tree.root is not None
    assert tree.root.isbn == make_book(20).isbn
    assert tree.root.left is not None and tree.root.left.isbn == make_book(10).isbn
    assert tree.root.right is not None and tree.root.right.isbn == make_book(30).isbn


def test_rr_rotation() -> None:
    tree = AVLTree()
    for suffix in (10, 20, 30):
        b = make_book(suffix)
        tree.insert(b.isbn, b)
        assert_avl_invariants(tree)

    assert tree.root is not None
    assert tree.root.isbn == make_book(20).isbn
    assert tree.root.left is not None and tree.root.left.isbn == make_book(10).isbn
    assert tree.root.right is not None and tree.root.right.isbn == make_book(30).isbn


def test_lr_rotation() -> None:
    tree = AVLTree()
    for suffix in (30, 10, 20):
        b = make_book(suffix)
        tree.insert(b.isbn, b)
        assert_avl_invariants(tree)

    assert tree.root is not None
    assert tree.root.isbn == make_book(20).isbn
    assert tree.root.left is not None and tree.root.left.isbn == make_book(10).isbn
    assert tree.root.right is not None and tree.root.right.isbn == make_book(30).isbn


def test_rl_rotation() -> None:
    tree = AVLTree()
    for suffix in (10, 30, 20):
        b = make_book(suffix)
        tree.insert(b.isbn, b)
        assert_avl_invariants(tree)

    assert tree.root is not None
    assert tree.root.isbn == make_book(20).isbn
    assert tree.root.left is not None and tree.root.left.isbn == make_book(10).isbn
    assert tree.root.right is not None and tree.root.right.isbn == make_book(30).isbn


def test_sorted_insertions_and_inorder_traversal() -> None:
    tree = AVLTree()
    suffixes = list(range(1, 32))
    for suffix in suffixes:
        b = make_book(suffix)
        tree.insert(b.isbn, b)
        assert_avl_invariants(tree)

    assert [b.isbn for b in tree.inorder_traversal()] == [
        make_book(s).isbn for s in suffixes
    ]
    assert tree.root is not None
    assert tree.root.height <= 6


def test_delete_leaf_one_child_two_children_and_root() -> None:
    tree = AVLTree()
    for suffix in (50, 30, 70, 20, 40, 60, 80, 65):
        b = make_book(suffix)
        tree.insert(b.isbn, b)
        assert_avl_invariants(tree)

    # Leaf
    assert tree.delete(make_book(20).isbn) is not None
    assert tree.search(make_book(20).isbn) is None
    assert_avl_invariants(tree)

    # One-child node
    assert tree.delete(make_book(60).isbn) is not None
    assert tree.search(make_book(60).isbn) is None
    assert_avl_invariants(tree)

    # Two-child node
    assert tree.delete(make_book(70).isbn) is not None
    assert tree.search(make_book(70).isbn) is None
    assert_avl_invariants(tree)

    # Root node
    assert tree.root is not None
    root_isbn = tree.root.isbn
    assert tree.delete(root_isbn) is not None
    assert tree.search(root_isbn) is None
    assert_avl_invariants(tree)

    # Missing ISBN
    assert tree.delete("9780000009999") is None
    assert_avl_invariants(tree)
