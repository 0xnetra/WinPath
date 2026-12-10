
import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_PATH = os.path.join(PROJECT_ROOT, "src")
sys.path.insert(0, SRC_PATH)

from smb.search import (
    search_inventory,
    search_by_extension,
    search_by_path,
    search_by_size,
    search_by_modified_date,
    filter_inventory
)


class TestSearch(unittest.TestCase):

    def setUp(self):
        self.files = [
            {
                "name": "notes.txt",
                "path": "Documents\\notes.txt",
                "extension": ".txt",
                "type": "file",
                "size": 73,
                "category": "Documents",
                "modified": "2026-12-02 09:38:38"
            },
            {
                "name": "accounts.txt",
                "path": "Documents\\Finance\\accounts.txt",
                "extension": ".txt",
                "type": "file",
                "size": 26,
                "category": "Documents",
                "modified": "2026-11-30 10:08:13"
            },
            {
                "name": "backup-notes.txt",
                "path": "Backups\\backup-notes.txt",
                "extension": ".txt",
                "type": "file",
                "size": 27,
                "category": "Documents",
                "modified": "2026-11-30 10:08:13"
            },
            {
                "name": "report.pdf",
                "path": "Reports\\report.pdf",
                "extension": ".pdf",
                "type": "file",
                "size": 2048,
                "category": "Documents",
                "modified": "2026-12-01 12:00:00"
            },
            {
                "name": "Documents",
                "path": "Documents",
                "extension": None,
                "type": "directory",
                "size": None,
                "category": "Directory",
                "modified": None
            }
        ]

    def test_filename_search_case_insensitive(self):
        results = search_inventory(self.files, keyword="BACKUP")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "backup-notes.txt")

    def test_extension_search(self):
        results = search_by_extension(self.files, "TXT")
        self.assertEqual(len(results), 3)

    def test_category_search(self):
        results = search_inventory(self.files, category="documents")
        self.assertEqual(len(results), 4)

    def test_path_search(self):
        results = search_by_path(self.files, "backups")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "backup-notes.txt")

    def test_size_search(self):
        results = search_by_size(self.files, min_size=25, max_size=30)
        self.assertEqual(len(results), 2)

    def test_modified_date_search(self):
        results = search_by_modified_date(
            self.files,
            start_date="2026-11-30",
            end_date="2026-12-01"
        )
        self.assertEqual(len(results), 3)

    def test_combined_filters(self):
        results = filter_inventory(
            self.files,
            extension="txt",
            path_keyword="Backups",
            start_date="2026-11-01",
            end_date="2026-12-03"
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "backup-notes.txt")

    def test_invalid_date_range(self):
        results = search_by_modified_date(
            self.files,
            start_date="2026-12-03",
            end_date="2026-11-01"
        )
        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()
