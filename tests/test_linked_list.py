"""Unit tests for the author ISBN singly linked list."""

from __future__ import annotations

import unittest

from linked_list import ISBNLinkedList
from models import DuplicateISBNError


class TestISBNLinkedList(unittest.TestCase):
    def test_empty_list(self) -> None:
        lst = ISBNLinkedList()
        self.assertTrue(lst.is_empty())
        self.assertEqual(len(lst), 0)
        self.assertEqual(lst.to_list(), [])
        self.assertFalse(lst.contains("9780000000001"))
        self.assertFalse(lst.remove("9780000000001"))

    def test_append_and_traversal_order(self) -> None:
        lst = ISBNLinkedList()
        isbns = ["9780000000001", "9780000000002", "9780000000003"]
        for isbn in isbns:
            lst.append(isbn)

        self.assertFalse(lst.is_empty())
        self.assertEqual(len(lst), 3)
        self.assertEqual(lst.to_list(), isbns)
        self.assertEqual(lst.head.isbn, isbns[0])
        self.assertEqual(lst.tail.isbn, isbns[-1])
        self.assertTrue(lst.contains(isbns[1]))

    def test_reject_duplicate_isbn(self) -> None:
        lst = ISBNLinkedList()
        lst.append("9780000000001")
        with self.assertRaises(DuplicateISBNError):
            lst.append("9780000000001")
        self.assertEqual(len(lst), 1)

    def test_remove_head_middle_tail_and_reappend(self) -> None:
        lst = ISBNLinkedList()
        lst.append("9780000000001")
        lst.append("9780000000002")
        lst.append("9780000000003")
        lst.append("9780000000004")

        # Remove middle
        self.assertTrue(lst.remove("9780000000002"))
        self.assertEqual(lst.to_list(), ["9780000000001", "9780000000003", "9780000000004"])
        self.assertEqual(lst.head.isbn, "9780000000001")
        self.assertEqual(lst.tail.isbn, "9780000000004")

        # Remove head
        self.assertTrue(lst.remove("9780000000001"))
        self.assertEqual(lst.to_list(), ["9780000000003", "9780000000004"])
        self.assertEqual(lst.head.isbn, "9780000000003")
        self.assertEqual(lst.tail.isbn, "9780000000004")

        # Remove tail
        self.assertTrue(lst.remove("9780000000004"))
        self.assertEqual(lst.to_list(), ["9780000000003"])
        self.assertEqual(lst.head.isbn, "9780000000003")
        self.assertEqual(lst.tail.isbn, "9780000000003")

        # Remove missing
        self.assertFalse(lst.remove("9780000009999"))

        # Remove last remaining item
        self.assertTrue(lst.remove("9780000000003"))
        self.assertTrue(lst.is_empty())
        self.assertIsNone(lst.head)
        self.assertIsNone(lst.tail)

        # Appending again after becoming empty must work cleanly
        lst.append("9780000000005")
        self.assertEqual(lst.to_list(), ["9780000000005"])
        self.assertEqual(lst.head.isbn, "9780000000005")
        self.assertEqual(lst.tail.isbn, "9780000000005")


if __name__ == "__main__":
    unittest.main()
