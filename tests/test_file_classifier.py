
import os
import sys
import unittest

# Add the src directory to Python's import path.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_PATH = os.path.join(PROJECT_ROOT, "src")
sys.path.insert(0, SRC_PATH)

from smb.file_classifier import classify_file


class TestFileClassifier(unittest.TestCase):

    def test_document_file(self):
        self.assertEqual(classify_file("notes.txt"), "Documents")

    def test_script_file(self):
        self.assertEqual(classify_file("scanner.py"), "Scripts")

    def test_archive_file(self):
        self.assertEqual(classify_file("backup.zip"), "Archives")

    def test_unknown_file(self):
        self.assertEqual(classify_file("photo.xyz"), "Unknown")

    def test_uppercase_extension(self):
        self.assertEqual(classify_file("REPORT.PDF"), "Documents")


if __name__ == "__main__":
    unittest.main()
