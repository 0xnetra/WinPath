
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from smb.downloader import download_remote_file


class TestDownloader(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_directory = os.getcwd()
        os.chdir(self.temp_dir.name)

        self.destination = os.path.join(
            self.temp_dir.name,
            "downloads"
        )

        self.connection = Mock()

        self.content = b"Test download content"

        entry = Mock()
        entry.get_longname.return_value = "notes.txt"
        entry.is_directory.return_value = False
        entry.get_filesize.return_value = len(self.content)

        self.connection.listPath.return_value = [entry]

        def mock_get_file(share, path, callback):
            callback(self.content)

        self.connection.getFile.side_effect = mock_get_file

    def tearDown(self):
        os.chdir(self.original_directory)
        self.temp_dir.cleanup()

    def test_successful_download(self):
        result = download_remote_file(
            self.connection,
            "127.0.0.1",
            "TestShare",
            "notes.txt",
            self.destination
        )

        self.assertIsNotNone(result)

        downloaded_path = os.path.join(
            self.destination,
            "notes.txt"
        )

        self.assertTrue(os.path.exists(downloaded_path))

        with open(downloaded_path, "rb") as file:
            self.assertEqual(file.read(), self.content)

        self.assertTrue(
            os.path.exists("reports/download_audit.jsonl")
        )

        with open(
            "reports/download_audit.jsonl",
            "r",
            encoding="utf-8"
        ) as file:
            audit_record = json.loads(file.readline())

        self.assertEqual(audit_record["status"], "success")

    def test_existing_file_is_not_overwritten(self):
        os.makedirs(self.destination, exist_ok=True)

        existing_path = os.path.join(
            self.destination,
            "notes.txt"
        )

        with open(existing_path, "wb") as file:
            file.write(b"Original content")

        result = download_remote_file(
            self.connection,
            "127.0.0.1",
            "TestShare",
            "notes.txt",
            self.destination
        )

        self.assertIsNone(result)

        with open(existing_path, "rb") as file:
            self.assertEqual(file.read(), b"Original content")

    def test_incomplete_download_removes_partial_file(self):
        self.connection.getFile.side_effect = (
            lambda share, path, callback:
            callback(b"Short")
        )

        result = download_remote_file(
            self.connection,
            "127.0.0.1",
            "TestShare",
            "notes.txt",
            self.destination
        )

        self.assertIsNone(result)

        downloaded_path = os.path.join(
            self.destination,
            "notes.txt"
        )

        self.assertFalse(os.path.exists(downloaded_path))


if __name__ == "__main__":
    unittest.main()
