"""Unit tests for the custom chained HashTable implementation."""

from __future__ import annotations

import pytest

from app.dsa.hash_table import HashTable


def test_insert_search_update_delete_and_contains() -> None:
    table = HashTable()
    assert len(table) == 0
    assert table.search("missing") is None
    assert table.contains("missing") is False
    assert table.update("missing", 123) is False
    assert table.delete("missing") is None

    table.insert("alpha", 1)
    table.insert("beta", 2)
    assert len(table) == 2
    assert table.contains("alpha") is True
    assert table.search("alpha") == 1
    assert table.search("beta") == 2

    assert table.update("alpha", 99) is True
    assert table.search("alpha") == 99

    assert table.delete("alpha") == 99
    assert len(table) == 1
    assert table.contains("alpha") is False
    assert table.search("alpha") is None
    assert table.search("beta") == 2


def test_reject_duplicate_key() -> None:
    table = HashTable()
    table.insert("key1", "val1")
    with pytest.raises(ValueError):
        table.insert("key1", "val2")
    assert table.search("key1") == "val1"
    assert len(table) == 1


def test_collision_chain_delete_head_middle_tail() -> None:
    # Capacity 1 with resizing disabled forces every key into bucket 0.
    table = HashTable(initial_capacity=1, max_load_factor=None)
    table.insert("k1", "v1")
    table.insert("k2", "v2")
    table.insert("k3", "v3")
    table.insert("k4", "v4")
    # Chain order (prepended): k4 (head) -> k3 -> k2 -> k1 (tail)
    assert len(table) == 4

    # Delete middle node (k3)
    assert table.delete("k3") == "v3"
    assert table.search("k3") is None
    assert table.search("k4") == "v4"
    assert table.search("k2") == "v2"
    assert table.search("k1") == "v1"

    # Delete head node (k4)
    assert table.delete("k4") == "v4"
    assert table.search("k4") is None
    assert table.search("k2") == "v2"
    assert table.search("k1") == "v1"

    # Delete tail node (k1)
    assert table.delete("k1") == "v1"
    assert table.search("k1") is None
    assert table.search("k2") == "v2"
    assert len(table) == 1

    # Delete last remaining node (k2)
    assert table.delete("k2") == "v2"
    assert len(table) == 0
    assert table.search("k2") is None


def test_resizing_preserves_all_entries() -> None:
    table = HashTable(initial_capacity=5, max_load_factor=0.75)
    expected = {f"key_{i}": f"value_{i}" for i in range(60)}
    for k, v in expected.items():
        table.insert(k, v)

    assert table.capacity > 5
    assert len(table) == 60
    for k, v in expected.items():
        assert table.search(k) == v
