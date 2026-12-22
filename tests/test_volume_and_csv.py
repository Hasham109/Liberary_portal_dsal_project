"""Volume and CSV integration tests (50+ books, 20+ members)."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from library_system import LibrarySystem
from models import Member
from tests.test_avl_tree import assert_avl_invariants


BOOKS_CSV = Path(__file__).resolve().parent.parent / "data" / "books.csv"


class TestVolumeAndCSV(unittest.TestCase):
    def test_load_50_books_and_20_members_and_run_workflows(self) -> None:
        lib = LibrarySystem()
        loaded_count, errors = lib.load_books_from_csv(BOOKS_CSV)

        self.assertEqual(errors, [])
        self.assertGreaterEqual(loaded_count, 50)
        self.assertEqual(len(lib.books), loaded_count)
        assert_avl_invariants(self, lib.books)

        # Register 20 members
        for i in range(1, 21):
            lib.add_member(Member(member_id=f"2025-EE-{i:03d}", name=f"Student {i}"))
        self.assertEqual(len(lib.members), 20)

        # Verify sorted order from AVL inorder traversal
        all_books = lib.list_all_books()
        self.assertEqual(len(all_books), loaded_count)
        isbns = [b.isbn for b in all_books]
        self.assertEqual(isbns, sorted(isbns))

        # Search by ISBN, exact normalized title, and multi-book author
        clean_code = lib.search_by_isbn("9780132350884")
        self.assertIsNotNone(clean_code)
        self.assertEqual(lib.search_by_title("  clean   CODE "), clean_code)

        robert_books = lib.search_by_author("robert martin")
        self.assertEqual(len(robert_books), 3)

        # Borrow & return across multiple members
        lib.borrow_book("2025-EE-001", "9780132350884")
        lib.borrow_book("2025-EE-002", "9780132350884")
        self.assertEqual(clean_code.available_copies, 3)

        lib.return_book("2025-EE-001", "9780132350884")
        self.assertEqual(clean_code.available_copies, 4)

    def test_csv_reports_invalid_rows_without_crashing(self) -> None:
        csv_content = (
            "ISBN,Title,Author,Year,Category,TotalCopies\n"
            "9780132350884,Clean Code,Robert Martin,2008,Programming,3\n"
            "BADISBN,Broken Book,Some Author,2020,CS,2\n"
            "9780134685991,Effective Python,Brett Slatkin,not_a_year,Programming,2\n"
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_csv = Path(tmp_dir) / "mixed.csv"
            tmp_csv.write_text(csv_content, encoding="utf-8")

            lib = LibrarySystem()
            loaded, errors = lib.load_books_from_csv(tmp_csv)

            self.assertEqual(loaded, 1)
            self.assertEqual(len(errors), 2)
            self.assertIsNotNone(lib.search_by_isbn("9780132350884"))


if __name__ == "__main__":
    unittest.main()
