"""Singly linked list of ISBN strings used as the value in the author index."""

from __future__ import annotations

from collections.abc import Iterator

from models import DuplicateISBNError


class ISBNNode:
    """A singly linked node holding a single 13-digit ISBN string."""

    def __init__(self, isbn: str, next_node: ISBNNode | None = None) -> None:
        self.isbn: str = isbn
        self.next: ISBNNode | None = next_node


class ISBNLinkedList:
    """Singly linked list of ISBNs with head and tail pointers for O(1) append."""

    def __init__(self) -> None:
        self.head: ISBNNode | None = None
        self.tail: ISBNNode | None = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[str]:
        current = self.head
        while current is not None:
            yield current.isbn
            current = current.next

    def is_empty(self) -> bool:
        """Return True if the list contains no ISBNs."""
        return self._size == 0

    def contains(self, isbn: str) -> bool:
        """Return True if isbn is present in this list."""
        current = self.head
        while current is not None:
            if current.isbn == isbn:
                return True
            current = current.next
        return False

    def append(self, isbn: str) -> None:
        """Append an ISBN to the tail in O(1) time. Rejects duplicates."""
        if self.contains(isbn):
            raise DuplicateISBNError(
                f"ISBN '{isbn}' is already in the author's ISBN list."
            )

        new_node = ISBNNode(isbn)
        if self.tail is None:
            self.head = new_node
            self.tail = new_node
        else:
            self.tail.next = new_node
            self.tail = new_node
        self._size += 1

    def remove(self, isbn: str) -> bool:
        """Remove the matching ISBN node. Return True if removed, False if absent."""
        previous: ISBNNode | None = None
        current = self.head

        while current is not None:
            if current.isbn == isbn:
                if previous is None:
                    self.head = current.next
                else:
                    previous.next = current.next

                if current is self.tail:
                    self.tail = previous

                self._size -= 1
                return True

            previous = current
            current = current.next

        return False

    def to_list(self) -> list[str]:
        """Return all ISBNs in traversal order as a Python list."""
        return list(self)
