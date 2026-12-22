"""Unit tests for the author ISBN singly linked list."""

from __future__ import annotations

import pytest

from app.dsa.linked_list import ISBNLinkedList
from app.models import DuplicateISBNError


def test_empty_list() -> None:
    lst = ISBNLinkedList()
    assert lst.is_empty() is True
    assert len(lst) == 0
    assert lst.to_list() == []
    assert lst.contains("9780000000001") is False
    assert lst.remove("9780000000001") is False


def test_append_and_traversal_order() -> None:
    lst = ISBNLinkedList()
    isbns = ["9780000000001", "9780000000002", "9780000000003"]
    for isbn in isbns:
        lst.append(isbn)

    assert lst.is_empty() is False
    assert len(lst) == 3
    assert lst.to_list() == isbns
    assert lst.head is not None and lst.head.isbn == isbns[0]
    assert lst.tail is not None and lst.tail.isbn == isbns[-1]
    assert lst.contains(isbns[1]) is True


def test_reject_duplicate_isbn() -> None:
    lst = ISBNLinkedList()
    lst.append("9780000000001")
    with pytest.raises(DuplicateISBNError):
        lst.append("9780000000001")
    assert len(lst) == 1


def test_remove_head_middle_tail_and_reappend() -> None:
    lst = ISBNLinkedList()
    lst.append("9780000000001")
    lst.append("9780000000002")
    lst.append("9780000000003")
    lst.append("9780000000004")

    # Remove middle
    assert lst.remove("9780000000002") is True
    assert lst.to_list() == ["9780000000001", "9780000000003", "9780000000004"]

    # Remove head
    assert lst.remove("9780000000001") is True
    assert lst.to_list() == ["9780000000003", "9780000000004"]
    assert lst.head is not None and lst.head.isbn == "9780000000003"

    # Remove tail
    assert lst.remove("9780000000004") is True
    assert lst.to_list() == ["9780000000003"]
    assert lst.tail is not None and lst.tail.isbn == "9780000000003"

    # Remove missing
    assert lst.remove("9780000009999") is False

    # Remove last remaining item
    assert lst.remove("9780000000003") is True
    assert lst.is_empty() is True
    assert lst.head is None
    assert lst.tail is None

    # Appending after becoming empty must work cleanly
    lst.append("9780000000005")
    assert lst.to_list() == ["9780000000005"]
    assert lst.head is not None and lst.head.isbn == "9780000000005"
    assert lst.tail is not None and lst.tail.isbn == "9780000000005"
