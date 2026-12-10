
import os
import sys
import unittest
from unittest.mock import Mock

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from smb.content_search import (
    search_remote_file,
    get_keyword_priority,
    get_overall_priority
)


class TestContentSearch(unittest.TestCase):

    def setUp(self):
        self.connection = Mock()

        self.content = (
            b"Username: test_admin\n"
            b"Password: ExamplePassword123"
        )

        entry = Mock()
        entry.get_longname.return_value = "notes.txt"
        entry.is_directory.return_value = False
        entry.get_filesize.return_value = len(self.content)

        self.connection.listPath.return_value = [entry]

        def mock_get_file(share, path, callback):
            callback(self.content)

        self.connection.getFile.side_effect = mock_get_file

    def test_keyword_match_is_case_insensitive(self):
        result = search_remote_file(
            self.connection,
            "TestShare",
            "notes.txt",
            ["password"]
        )

        self.assertEqual(result["status"], "scanned")
        self.assertEqual(result["matches"], ["password"])

    def test_keyword_priority(self):
        self.assertEqual(
            get_keyword_priority("password"),
            "HIGH"
        )

        self.assertEqual(
            get_keyword_priority("username"),
            "MEDIUM"
        )

        self.assertEqual(
            get_keyword_priority("unknown"),
            "LOW"
        )

    def test_overall_priority(self):
        self.assertEqual(
            get_overall_priority(["username", "password"]),
            "HIGH"
        )

    def test_empty_matches_have_low_priority(self):
        self.assertEqual(
            get_overall_priority([]),
            "LOW"
        )

    def test_non_text_file_is_skipped(self):
        result = search_remote_file(
            self.connection,
            "TestShare",
            "image.png",
            ["password"]
        )

        self.assertEqual(result["status"], "skipped")


if __name__ == "__main__":
    unittest.main()
