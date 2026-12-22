"""Singly linked-list structures for hash-table bucket chains and author ISBN lists.

Important distinction:
1. BucketChainNode is used internally by HashTable to resolve bucket collisions
   via separate chaining.
2. AuthorISBNNode and ISBNLinkedList store the list of ISBN strings belonging to
   a single author in the author index.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from app.models import DuplicateISBNError


class BucketChainNode:
    """Linked-list node for resolving hash-table bucket collisions (Role 1)."""

    def __init__(
        self, key: str, value: Any, next_node: BucketChainNode | None = None
    ) -> None:
        self.key: str = key
        self.value: Any = value
        self.next: BucketChainNode | None = next_node


class AuthorISBNNode:
    """Singly linked-list node holding one ISBN belonging to an author (Role 2)."""

    def __init__(self, isbn: str, next_node: AuthorISBNNode | None = None) -> None:
        self.isbn: str = isbn
        self.next: AuthorISBNNode | None = next_node


class ISBNLinkedList:
    """Singly linked list of ISBN strings with head and tail pointers."""

    def __init__(self) -> None:
        self.head: AuthorISBNNode | None = None
        self.tail: AuthorISBNNode | None = None
        self._size: int = 0

    def __len__(self) -> int:
        """Return the number of ISBNs in the author's list.

        Inputs:
            None.
        Returns:
            Integer count of ISBN nodes.
        Steps:
            1. Return the maintained _size counter.
        Time Complexity:
            O(1).
        """
        return self._size

    def __iter__(self) -> Iterator[str]:
        """Yield each ISBN string from head to tail.

        Inputs:
            None.
        Returns:
            Iterator over 13-digit ISBN strings.
        Steps:
            1. Start at self.head and follow next pointers until None.
        Time Complexity:
            O(k), where k is the number of ISBNs in this author's list.
        """
        current_node = self.head
        while current_node is not None:
            yield current_node.isbn
            current_node = current_node.next

    def is_empty(self) -> bool:
        """Return True if the author has no ISBNs in this list.

        Inputs:
            None.
        Returns:
            Boolean indicating whether _size == 0.
        Steps:
            1. Compare _size to 0.
        Time Complexity:
            O(1).
        """
        return self._size == 0

    def contains(self, isbn: str) -> bool:
        """Check whether an ISBN is present in the list.

        Inputs:
            isbn: 13-digit ISBN string to search for.
        Returns:
            True if found, False otherwise.
        Steps:
            1. Traverse from head to tail comparing each node's isbn.
        Time Complexity:
            O(k), where k is the number of ISBNs for this author.
        """
        current_node = self.head
        while current_node is not None:
            if current_node.isbn == isbn:
                return True
            current_node = current_node.next
        return False

    def append(self, isbn: str) -> None:
        """Append a new ISBN to the tail of the list.

        Inputs:
            isbn: 13-digit ISBN string to add.
        Returns:
            None. Raises DuplicateISBNError if isbn is already present.
        Steps:
            1. Verify isbn is not already in the list.
            2. Create a new AuthorISBNNode.
            3. Link it at self.tail (and self.head if the list was empty).
        Time Complexity:
            O(k) due to the duplicate check (O(1) for the tail pointer append itself).
        """
        if self.contains(isbn):
            raise DuplicateISBNError(
                f"ISBN '{isbn}' is already in the author's ISBN list."
            )

        new_node = AuthorISBNNode(isbn)
        if self.tail is None:
            self.head = new_node
            self.tail = new_node
        else:
            self.tail.next = new_node
            self.tail = new_node
        self._size += 1

    def remove(self, isbn: str) -> bool:
        """Remove the matching ISBN node from the list.

        Inputs:
            isbn: 13-digit ISBN string to remove.
        Returns:
            True if the ISBN was found and removed, False if absent.
        Steps:
            1. Traverse with previous_node and current_node pointers.
            2. Unlink current_node (updating head if first, tail if last).
            3. Decrement _size.
        Time Complexity:
            O(k), where k is the number of ISBNs for this author.
        """
        previous_node: AuthorISBNNode | None = None
        current_node = self.head

        while current_node is not None:
            if current_node.isbn == isbn:
                if previous_node is None:
                    self.head = current_node.next
                else:
                    previous_node.next = current_node.next

                if current_node is self.tail:
                    self.tail = previous_node

                self._size -= 1
                return True

            previous_node = current_node
            current_node = current_node.next

        return False

    def to_list(self) -> list[str]:
        """Return all ISBNs in traversal order as a Python list.

        Inputs:
            None.
        Returns:
            List of ISBN strings from head to tail.
        Steps:
            1. Iterate through the linked list and collect each ISBN.
        Time Complexity:
            O(k).
        """
        return list(self)
