"""Custom hash table using separate chaining with linked-list nodes."""

from __future__ import annotations

from typing import Any


class HashNode:
    """A single key-value entry in a hash bucket's collision chain."""

    def __init__(self, key: str, value: Any, next_node: HashNode | None = None) -> None:
        self.key: str = key
        self.value: Any = value
        self.next: HashNode | None = next_node


def _is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    factor = 3
    while factor * factor <= n:
        if n % factor == 0:
            return False
        factor += 2
    return True


def _next_prime(minimum: int) -> int:
    candidate = minimum if minimum % 2 == 1 else minimum + 1
    while not _is_prime(candidate):
        candidate += 2
    return candidate


class HashTable:
    """Custom hash table for string keys using separate chaining and dynamic resizing."""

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
        self._buckets: list[HashNode | None] = [None] * self._capacity
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    @property
    def capacity(self) -> int:
        """Return the current number of buckets."""
        return self._capacity

    def _hash(self, key: str) -> int:
        """Compute a bucket index using a polynomial rolling hash over characters."""
        if not isinstance(key, str):
            raise TypeError("HashTable keys must be strings.")
        hash_value = 0
        for ch in key:
            hash_value = (hash_value * 31 + ord(ch)) % self._capacity
        return hash_value

    def _find_node(self, key: str) -> HashNode | None:
        index = self._hash(key)
        current = self._buckets[index]
        while current is not None:
            if current.key == key:
                return current
            current = current.next
        return None

    def insert(self, key: str, value: Any) -> None:
        """Insert a new key-value pair. Raises ValueError if key already exists."""
        index = self._hash(key)
        current = self._buckets[index]
        while current is not None:
            if current.key == key:
                raise ValueError(f"Duplicate key '{key}' cannot be inserted.")
            current = current.next

        # Prepend new node to the bucket chain in O(1) time.
        self._buckets[index] = HashNode(key, value, self._buckets[index])
        self._size += 1

        if (
            self._max_load_factor is not None
            and (self._size / self._capacity) > self._max_load_factor
        ):
            self._resize()

    def search(self, key: str) -> Any | None:
        """Return the value associated with key, or None if not found."""
        node = self._find_node(key)
        return node.value if node is not None else None

    def contains(self, key: str) -> bool:
        """Return True if key exists in the hash table, else False."""
        return self._find_node(key) is not None

    def update(self, key: str, value: Any) -> bool:
        """Update an existing key's value. Return True if updated, False if absent."""
        node = self._find_node(key)
        if node is None:
            return False
        node.value = value
        return True

    def delete(self, key: str) -> Any | None:
        """Remove key from the hash table and return its value, or None if absent."""
        index = self._hash(key)
        previous: HashNode | None = None
        current = self._buckets[index]

        while current is not None:
            if current.key == key:
                if previous is None:
                    self._buckets[index] = current.next
                else:
                    previous.next = current.next
                self._size -= 1
                return current.value
            previous = current
            current = current.next

        return None

    def _resize(self) -> None:
        """Expand bucket array to the next prime >= 2 * capacity + 1 and rehash."""
        old_buckets = self._buckets
        self._capacity = _next_prime(self._capacity * 2 + 1)
        self._buckets = [None] * self._capacity

        for head in old_buckets:
            current = head
            while current is not None:
                next_node = current.next
                new_index = self._hash(current.key)
                current.next = self._buckets[new_index]
                self._buckets[new_index] = current
                current = next_node
