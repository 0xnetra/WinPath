
import os
import sys
import unittest
from unittest.mock import Mock, patch

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from smb.file_reader import preview_remote_file


class TestFileReader(unittest.TestCase):

    def setUp(self):
        self.connection = Mock()
        self.content = b"Internal meeting notes"

        entry = Mock()
        entry.get_longname.return_value = "notes.txt"
        entry.is_directory.return_value = False
        entry.get_filesize.return_value = len(self.content)

        self.connection.listPath.return_value = [entry]

        def mock_get_file(share, path, callback):
            callback(self.content)

        self.connection.getFile.side_effect = mock_get_file

    def test_successful_preview(self):
        with patch("builtins.print") as mocked_print:
            preview_remote_file(
                self.connection,
                "TestShare",
                "notes.txt"
            )

        printed_output = "\n".join(
            str(call) for call in mocked_print.call_args_list
        )

        self.assertIn("Internal meeting notes", printed_output)
        self.connection.getFile.assert_called_once()

    def test_file_exceeding_preview_limit_is_rejected(self):
        with patch("builtins.print") as mocked_print:
            preview_remote_file(
                self.connection,
                "TestShare",
                "notes.txt",
                max_size=5
            )

        printed_output = "\n".join(
            str(call) for call in mocked_print.call_args_list
        )

        self.assertIn("too large to preview", printed_output)
        self.connection.getFile.assert_not_called()

    def test_invalid_remote_path_is_rejected(self):
        with patch("builtins.print") as mocked_print:
            preview_remote_file(
                self.connection,
                "TestShare",
                "../notes.txt"
            )

        printed_output = "\n".join(
            str(call) for call in mocked_print.call_args_list
        )

        self.assertIn("Invalid remote file path", printed_output)
        self.connection.listPath.assert_not_called()


if __name__ == "__main__":
    unittest.main()
