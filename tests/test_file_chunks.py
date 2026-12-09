import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from bridge.file_reader import read_text_file_chunk
from bridge.main import app


class FileChunkReaderTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_reads_requested_line_range(self):
        path = self.root / "large.txt"
        path.write_text("one\ntwo\nthree\nfour\n", encoding="utf-8")

        result = read_text_file_chunk(path, start_line=2, max_lines=2)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"].replace("\r\n", "\n"), "two\nthree\n")
        self.assertEqual(result["start_line"], 2)
        self.assertEqual(result["end_line"], 3)
        self.assertTrue(result["has_more"])

    def test_last_chunk_reports_no_more_content(self):
        path = self.root / "large.txt"
        path.write_text("one\ntwo\nthree", encoding="utf-8")

        result = read_text_file_chunk(path, start_line=3, max_lines=2)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "three")
        self.assertEqual(result["end_line"], 3)
        self.assertFalse(result["has_more"])

    def test_empty_file_returns_empty_chunk(self):
        path = self.root / "empty.txt"
        path.write_bytes(b"")

        result = read_text_file_chunk(path)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "")
        self.assertIsNone(result["end_line"])
        self.assertFalse(result["has_more"])

    def test_reads_file_larger_than_one_mib(self):
        path = self.root / "large.txt"
        path.write_text(("line content\n" * 100000), encoding="utf-8")

        result = read_text_file_chunk(path, start_line=99998, max_lines=2)

        self.assertTrue(result["success"])
        self.assertEqual(result["start_line"], 99998)
        self.assertEqual(result["end_line"], 99999)
        self.assertTrue(result["has_more"])

    def test_preserves_windows_line_endings(self):
        path = self.root / "windows.txt"
        path.write_bytes(b"first\r\nsecond\r\n")

        result = read_text_file_chunk(path, start_line=1, max_lines=1)

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "first\r\n")

    def test_rejects_secret_file(self):
        path = self.root / ".env"
        path.write_text("SECRET=value", encoding="utf-8")

        result = read_text_file_chunk(path)

        self.assertFalse(result["success"])
        self.assertIn("secret", result["error"].lower())

    def test_rejects_unsupported_file(self):
        path = self.root / "image.png"
        path.write_bytes(b"binary")

        result = read_text_file_chunk(path)

        self.assertFalse(result["success"])
        self.assertIn("unsupported", result["error"].lower())

    def test_rejects_invalid_line_range(self):
        path = self.root / "example.txt"
        path.write_text("hello", encoding="utf-8")

        result = read_text_file_chunk(path, start_line=0, max_lines=5)

        self.assertFalse(result["success"])
        self.assertIn("invalid", result["error"].lower())


    def test_chunk_reader_decodes_supported_encodings(self):
        cases = (
            ("utf-8", "utf-8"),
            ("utf-8-sig", "utf-8-sig"),
            ("utf-16", "utf-16"),
            ("utf-32", "utf-32"),
            ("cp1252", "cp1252"),
        )
        original = "caf\u00e9 on the first line\nSecond line"

        for label, encoding in cases:
            with self.subTest(encoding=label):
                path = self.root / f"encoding_{label}.txt"
                path.write_bytes(original.encode(encoding))

                result = read_text_file_chunk(
                    path,
                    start_line=1,
                    max_lines=2
                )

                self.assertTrue(result["success"], result["error"])
                self.assertEqual(result["content"], original)
                self.assertEqual(result["encoding"], encoding)

class FileChunkAPITests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        (self.root / "large.txt").write_text(
            "one\ntwo\nthree\nfour\n",
            encoding="utf-8"
        )

        self.project = {
            "project_id": "chunk-test-project",
            "project_name": "ChunkTest",
            "project_root": str(self.root),
            "status": "loaded",
            "loaded_at": "2026-12-08T00:00:00+00:00",
            "last_scanned": None,
            "exists": True
        }

        self.route_patch = patch(
            "bridge.api.routes.get_active_project",
            return_value=self.project
        )
        self.loader_patch = patch(
            "bridge.project_loader.get_active_project",
            return_value=self.project
        )

        self.route_patch.start()
        self.loader_patch.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.route_patch.stop()
        self.loader_patch.stop()
        self.temp.cleanup()

    def test_chunk_endpoint_returns_requested_lines(self):
        response = self.client.get(
            "/api/v1/project/file/chunk",
            params={
                "path": "large.txt",
                "start_line": 2,
                "max_lines": 2
            }
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["content"].replace("\r\n", "\n"), "two\nthree\n")
        self.assertEqual(data["start_line"], 2)
        self.assertEqual(data["end_line"], 3)
        self.assertTrue(data["has_more"])

    def test_chunk_endpoint_rejects_secret_file(self):
        (self.root / ".env").write_text("SECRET=value", encoding="utf-8")

        response = self.client.get(
            "/api/v1/project/file/chunk",
            params={"path": ".env"}
        )

        self.assertEqual(response.status_code, 403)

    def test_chunk_endpoint_enforces_maximum_lines(self):
        response = self.client.get(
            "/api/v1/project/file/chunk",
            params={"path": "large.txt", "max_lines": 2001}
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
