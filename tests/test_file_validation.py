import tempfile
import unittest
from pathlib import Path

from bridge.file_reader import validate_readable_file


class FileValidationTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.python_file = self.root / "example.py"
        self.python_file.write_text("print('hello')", encoding="utf-8")

        self.secret_file = self.root / ".env"
        self.secret_file.write_text("TOKEN=private", encoding="utf-8")

        self.unsupported_file = self.root / "program.exe"
        self.unsupported_file.write_bytes(b"binary")

        self.secret_directory = self.root / "secrets"
        self.secret_directory.mkdir()
        self.nested_secret = self.secret_directory / "notes.txt"
        self.nested_secret.write_text("private", encoding="utf-8")

        self.directory = self.root / "folder"
        self.directory.mkdir()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_allows_supported_text_file(self):
        allowed, message = validate_readable_file(self.python_file)
        self.assertTrue(allowed, message)

    def test_rejects_secret_filename(self):
        allowed, message = validate_readable_file(self.secret_file)
        self.assertFalse(allowed)
        self.assertIn("secrets", message.lower())

    def test_rejects_file_inside_secret_directory(self):
        allowed, message = validate_readable_file(self.nested_secret)
        self.assertFalse(allowed)
        self.assertIn("secrets", message.lower())

    def test_rejects_unsupported_file_type(self):
        allowed, message = validate_readable_file(self.unsupported_file)
        self.assertFalse(allowed)
        self.assertIn("unsupported", message.lower())

    def test_rejects_directory(self):
        allowed, message = validate_readable_file(self.directory)
        self.assertFalse(allowed)
        self.assertIn("not a file", message.lower())

    def test_rejects_missing_file(self):
        allowed, message = validate_readable_file(
            self.root / "missing.py"
        )
        self.assertFalse(allowed)
        self.assertIn("not a file", message.lower())


if __name__ == "__main__":
    unittest.main()
