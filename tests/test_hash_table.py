"""Unit tests for the custom chained HashTable implementation."""

from __future__ import annotations

import unittest

from hash_table import HashTable


class TestHashTable(unittest.TestCase):
    def test_insert_search_update_delete_and_contains(self) -> None:
        table = HashTable()
        self.assertEqual(len(table), 0)
        self.assertIsNone(table.search("missing"))
        self.assertFalse(table.contains("missing"))
        self.assertFalse(table.update("missing", 123))
        self.assertIsNone(table.delete("missing"))

        table.insert("alpha", 1)
        table.insert("beta", 2)
        self.assertEqual(len(table), 2)
        self.assertTrue(table.contains("alpha"))
        self.assertEqual(table.search("alpha"), 1)
        self.assertEqual(table.search("beta"), 2)

        self.assertTrue(table.update("alpha", 99))
        self.assertEqual(table.search("alpha"), 99)

        removed = table.delete("alpha")
        self.assertEqual(removed, 99)
        self.assertEqual(len(table), 1)
        self.assertFalse(table.contains("alpha"))
        self.assertIsNone(table.search("alpha"))
        self.assertEqual(table.search("beta"), 2)

    def test_reject_duplicate_key(self) -> None:
        table = HashTable()
        table.insert("key1", "val1")
        with self.assertRaises(ValueError):
            table.insert("key1", "val2")
        self.assertEqual(table.search("key1"), "val1")
        self.assertEqual(len(table), 1)

    def test_collision_chain_delete_head_middle_tail(self) -> None:
        # Capacity 1 with resizing disabled forces every key into bucket 0.
        table = HashTable(initial_capacity=1, max_load_factor=None)
        table.insert("k1", "v1")
        table.insert("k2", "v2")
        table.insert("k3", "v3")
        table.insert("k4", "v4")
        # Chain order (prepended): k4 (head) -> k3 -> k2 -> k1 (tail)
        self.assertEqual(len(table), 4)

        # Delete middle node (k3)
        self.assertEqual(table.delete("k3"), "v3")
        self.assertIsNone(table.search("k3"))
        self.assertEqual(table.search("k4"), "v4")
        self.assertEqual(table.search("k2"), "v2")
        self.assertEqual(table.search("k1"), "v1")

        # Delete head node (k4)
        self.assertEqual(table.delete("k4"), "v4")
        self.assertIsNone(table.search("k4"))
        self.assertEqual(table.search("k2"), "v2")
        self.assertEqual(table.search("k1"), "v1")

        # Delete tail node (k1)
        self.assertEqual(table.delete("k1"), "v1")
        self.assertIsNone(table.search("k1"))
        self.assertEqual(table.search("k2"), "v2")
        self.assertEqual(len(table), 1)

        # Delete last remaining node (k2)
        self.assertEqual(table.delete("k2"), "v2")
        self.assertEqual(len(table), 0)
        self.assertIsNone(table.search("k2"))

    def test_resizing_preserves_all_entries(self) -> None:
        table = HashTable(initial_capacity=5, max_load_factor=0.75)
        expected = {f"key_{i}": f"value_{i}" for i in range(60)}
        for k, v in expected.items():
            table.insert(k, v)

        self.assertGreater(table.capacity, 5)
        self.assertEqual(len(table), 60)
        for k, v in expected.items():
            self.assertEqual(table.search(k), v)


if __name__ == "__main__":
    unittest.main()
