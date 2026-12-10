
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from smb.reporting import save_investigation_report


class TestReporting(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_directory = os.getcwd()
        os.chdir(self.temp_dir.name)

    def tearDown(self):
        os.chdir(self.original_directory)
        self.temp_dir.cleanup()

    def test_save_report(self):
        filepath = save_investigation_report(
            "127.0.0.1",
            "TestShare",
            "Credential Investigation",
            ["password", "username"],
            [{"priority": "HIGH", "path": "notes.txt"}],
            {"files_scanned": 1, "files_with_matches": 1}
        )

        self.assertIsNotNone(filepath)
        self.assertTrue(os.path.exists(filepath))

        with open(filepath, "r", encoding="utf-8") as file:
            report = json.load(file)

        self.assertEqual(report["target"], "127.0.0.1")
        self.assertEqual(report["share"], "TestShare")
        self.assertEqual(report["profile"], "Credential Investigation")
        self.assertEqual(len(report["findings"]), 1)

    def test_invalid_input_is_rejected(self):
        filepath = save_investigation_report(
            "",
            "TestShare",
            "Credential Investigation",
            ["password"],
            [],
            {}
        )

        self.assertIsNone(filepath)

    def test_existing_report_is_not_overwritten(self):
        first_path = save_investigation_report(
            "127.0.0.1",
            "TestShare",
            "Credential Investigation",
            ["password"],
            [],
            {}
        )

        with patch(
            "smb.reporting.datetime"
        ) as mocked_datetime:
            from datetime import datetime, timezone

            fixed_time = datetime(2026, 12, 8, tzinfo=timezone.utc)
            mocked_datetime.now.return_value = fixed_time
            mocked_datetime.strftime = datetime.strftime

            second_path = save_investigation_report(
                "127.0.0.1",
                "TestShare",
                "Credential Investigation",
                ["password"],
                [],
                {}
            )

        self.assertIsNotNone(first_path)
        self.assertIsNotNone(second_path)
        self.assertNotEqual(first_path, second_path)


if __name__ == "__main__":
    unittest.main()
