
import json
import os
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_PATH = os.path.join(PROJECT_ROOT, "src")
sys.path.insert(0, SRC_PATH)

from smb.search import load_inventory


class TestInventory(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.inventory_path = os.path.join(
            self.temp_dir.name, "inventory.json"
        )

        self.sample_file = {
            "name": "notes.txt",
            "path": "Documents\\notes.txt",
            "extension": ".txt",
            "type": "file",
            "size": 73,
            "category": "Documents",
            "modified": "2026-12-02 09:38:38"
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_load_new_inventory_with_metadata(self):
        inventory = {
            "server": "127.0.0.1",
            "share": "WinPath-Test",
            "scanned_at": "2026-12-07T13:17:16+00:00",
            "files": [self.sample_file]
        }

        with open(self.inventory_path, "w", encoding="utf-8") as file:
            json.dump(inventory, file)

        results, metadata = load_inventory(
            self.inventory_path,
            include_metadata=True
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(metadata["server"], "127.0.0.1")
        self.assertEqual(metadata["share"], "WinPath-Test")

    def test_load_legacy_inventory(self):
        with open(self.inventory_path, "w", encoding="utf-8") as file:
            json.dump([self.sample_file], file)

        results = load_inventory(self.inventory_path)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "notes.txt")

    def test_reject_invalid_inventory_structure(self):
        with open(self.inventory_path, "w", encoding="utf-8") as file:
            json.dump({"files": "not a list"}, file)

        results = load_inventory(self.inventory_path)

        self.assertEqual(results, [])

    def test_reject_invalid_json(self):
        with open(self.inventory_path, "w", encoding="utf-8") as file:
            file.write("{invalid json")

        results = load_inventory(self.inventory_path)

        self.assertEqual(results, [])

    def test_missing_inventory_file(self):
        results = load_inventory(
            os.path.join(self.temp_dir.name, "missing.json")
        )

        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()
