"""Custom hash table using separate chaining with linked-list bucket nodes."""

from __future__ import annotations

from typing import Any

from app.dsa.linked_list import BucketChainNode


def _is_prime(number: int) -> bool:
    if number < 2:
        return False
    if number == 2:
        return True
    if number % 2 == 0:
        return False
    factor = 3
    while factor * factor <= number:
        if number % factor == 0:
            return False
        factor += 2
    return True


def _next_prime(minimum: int) -> int:
    candidate = minimum if minimum % 2 == 1 else minimum + 1
    while not _is_prime(candidate):
        candidate += 2
    return candidate


class HashTable:
    """Custom hash table for string keys using separate chaining and resizing."""

    def __init__(
        self,
        initial_capacity: int = 53,
        max_load_factor: float | None = 0.75,
    ) -> None:
        if isinstance(initial_capacity, bool) or not isinstance(initial_capacity, int):
            raise TypeError("initial_capacity must be an integer.")
        if initial_capacity < 1:
            raise ValueError("initial_capacity must be at least 1.")
        if max_load_factor is not None and max_load_factor <= 0:
            raise ValueError("max_load_factor must be positive or None.")

        self._capacity: int = initial_capacity
        self._max_load_factor: float | None = max_load_factor
        # Bucket array stores heads of BucketChainNode linked lists (no Python dict).
        self._buckets: list[BucketChainNode | None] = [None] * self._capacity
        self._size: int = 0

    def __len__(self) -> int:
        """Return the number of key-value entries in the hash table.

        Inputs:
            None.
        Returns:
            Integer count of stored entries.
        Steps:
            1. Return the maintained _size counter.
        Time Complexity:
            O(1).
        """
        return self._size

    @property
    def capacity(self) -> int:
        """Return the current number of hash buckets."""
        return self._capacity

    def _hash(self, key: str) -> int:
        """Compute a bucket index using a polynomial rolling hash."""
        if not isinstance(key, str):
            raise TypeError("HashTable keys must be strings.")
        hash_value = 0
        for character in key:
            hash_value = (hash_value * 31 + ord(character)) % self._capacity
        return hash_value

    def _find_node(self, key: str) -> BucketChainNode | None:
        bucket_index = self._hash(key)
        current_node = self._buckets[bucket_index]
        while current_node is not None:
            if current_node.key == key:
                return current_node
            current_node = current_node.next
        return None

    def insert(self, key: str, value: Any) -> None:
        """Insert a new key-value pair into the hash table.

        Inputs:
            key: Unique string key.
            value: Associated value to store.
        Returns:
            None. Raises ValueError if key already exists.
        Steps:
            1. Compute bucket_index using the polynomial rolling hash.
            2. Walk the bucket chain to reject duplicate keys.
            3. Prepend a new BucketChainNode at the head of the bucket.
            4. Resize and rehash if load factor exceeds max_load_factor.
        Time Complexity:
            O(1) average case (amortized across resizes); O(n) worst case.
        """
        bucket_index = self._hash(key)
        current_node = self._buckets[bucket_index]
        while current_node is not None:
            if current_node.key == key:
                raise ValueError(f"Duplicate key '{key}' cannot be inserted.")
            current_node = current_node.next

        self._buckets[bucket_index] = BucketChainNode(
            key, value, self._buckets[bucket_index]
        )
        self._size += 1

        if (
            self._max_load_factor is not None
            and (self._size / self._capacity) > self._max_load_factor
        ):
            self._resize()

    def search(self, key: str) -> Any | None:
        """Look up the value stored under key.

        Inputs:
            key: String key to locate.
        Returns:
            The stored value if found, or None if absent.
        Steps:
            1. Compute bucket_index and traverse its collision chain.
            2. Return node.value on exact key match, else None.
        Time Complexity:
            O(1) average case; O(n) worst case if all keys collide.
        """
        node = self._find_node(key)
        return node.value if node is not None else None

    def contains(self, key: str) -> bool:
        """Check whether key exists in the hash table.

        Inputs:
            key: String key to check.
        Returns:
            True if key is present, False otherwise.
        Steps:
            1. Search for the node in its bucket chain.
        Time Complexity:
            O(1) average case; O(n) worst case.
        """
        return self._find_node(key) is not None

    def update(self, key: str, value: Any) -> bool:
        """Update the value for an existing key.

        Inputs:
            key: Existing string key.
            value: Replacement value.
        Returns:
            True if key was found and updated, False if key does not exist.
        Steps:
            1. Locate the BucketChainNode for key.
            2. Overwrite node.value if found.
        Time Complexity:
            O(1) average case; O(n) worst case.
        """
        node = self._find_node(key)
        if node is None:
            return False
        node.value = value
        return True

    def delete(self, key: str) -> Any | None:
        """Remove key and its value from the hash table.

        Inputs:
            key: String key to remove.
        Returns:
            The removed value if found, or None if absent.
        Steps:
            1. Compute bucket_index.
            2. Traverse the bucket chain with previous_node and current_node.
            3. Unlink current_node (head, middle, or tail) and decrement _size.
        Time Complexity:
            O(1) average case; O(n) worst case.
        """
        bucket_index = self._hash(key)
        previous_node: BucketChainNode | None = None
        current_node = self._buckets[bucket_index]

        while current_node is not None:
            if current_node.key == key:
                if previous_node is None:
                    self._buckets[bucket_index] = current_node.next
                else:
                    previous_node.next = current_node.next
                self._size -= 1
                return current_node.value
            previous_node = current_node
            current_node = current_node.next

        return None

    def _resize(self) -> None:
        old_buckets = self._buckets
        self._capacity = _next_prime(self._capacity * 2 + 1)
        self._buckets = [None] * self._capacity

        for head in old_buckets:
            current_node = head
            while current_node is not None:
                next_node = current_node.next
                new_index = self._hash(current_node.key)
                current_node.next = self._buckets[new_index]
                self._buckets[new_index] = current_node
                current_node = next_node
