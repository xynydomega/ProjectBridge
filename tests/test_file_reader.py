import tempfile
import unittest
from pathlib import Path

from bridge.file_reader import read_text_file, MAX_FILE_SIZE_BYTES


class TestFileReader(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_reads_utf8_file(self):
        path = self.root / "example.py"
        path.write_text("answer = 42", encoding="utf-8")

        result = read_text_file(path)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "answer = 42")
        self.assertEqual(result["encoding"], "UTF-8")
        self.assertIsNone(result["error"])

    def test_reads_utf8_bom_file(self):
        path = self.root / "example.py"
        path.write_bytes("hello".encode("utf-8-sig"))

        result = read_text_file(path)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "hello")
        self.assertEqual(result["encoding"], "UTF-8 BOM")

    def test_reads_utf16_file(self):
        path = self.root / "example.txt"
        path.write_bytes("hello".encode("utf-16"))

        result = read_text_file(path)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "hello")
        self.assertEqual(result["encoding"], "UTF-16")

    def test_reads_windows_1252_file(self):
        path = self.root / "example.txt"
        path.write_bytes(b"caf\xe9")

        result = read_text_file(path)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "caf\u00e9")
        self.assertEqual(result["encoding"], "Windows-1252")

    def test_rejects_secret_file(self):
        path = self.root / ".env"
        path.write_text("SECRET=value", encoding="utf-8")

        result = read_text_file(path)

        self.assertFalse(result["success"])
        self.assertIsNone(result["content"])
        self.assertIn("secret", result["error"].lower())

    def test_rejects_unsupported_file(self):
        path = self.root / "image.png"
        path.write_bytes(b"binary data")

        result = read_text_file(path)

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Unsupported file type.")

    def test_rejects_file_over_size_limit(self):
        path = self.root / "large.txt"
        path.write_bytes(b"a" * (MAX_FILE_SIZE_BYTES + 1))

        result = read_text_file(path)

        self.assertFalse(result["success"])
        self.assertIn("size limit", result["error"].lower())

    def test_handles_missing_file(self):
        path = self.root / "missing.txt"

        result = read_text_file(path)

        self.assertFalse(result["success"])
        self.assertIsNone(result["content"])
        self.assertEqual(result["error"], "File does not exist.")


    def test_reads_utf32_file(self):
        path = self.root / "example.txt"
        path.write_bytes("Hello UTF-32".encode("utf-32"))

        result = read_text_file(path)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "Hello UTF-32")
        self.assertEqual(result["encoding"], "UTF-32")

    def test_reads_empty_file(self):
        path = self.root / "empty.txt"
        path.write_bytes(b"")

        result = read_text_file(path)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "")
        self.assertEqual(result["encoding"], "UTF-8")

    def test_preserves_line_breaks_and_whitespace(self):
        original = "  First line  \n\n    Second line\n"
        path = self.root / "formatted.txt"
        path.write_bytes(original.encode("utf-8"))

        result = read_text_file(path)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], original)


if __name__ == "__main__":
    unittest.main()
