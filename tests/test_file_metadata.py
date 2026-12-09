import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from bridge.main import app


class FileMetadataAPITests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        (self.root / "main.py").write_text(
            "print('hello')\n",
            encoding="utf-8"
        )
        (self.root / "README.md").write_text(
            "# Example\n",
            encoding="utf-8"
        )
        (self.root / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n")

        self.project = {
            "project_id": "metadata-test-project",
            "project_name": "MetadataTest",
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

    def test_file_listing_includes_format_metadata(self):
        response = self.client.get("/api/v1/project/files")

        self.assertEqual(response.status_code, 200)

        files = response.json()["data"]["files"]
        python_file = next(item for item in files if item["path"] == "main.py")

        self.assertEqual(python_file["extension"], ".py")
        self.assertEqual(python_file["format"], "Python")
        self.assertEqual(python_file["category"], "source_code")
        self.assertEqual(python_file["programming_language"], "Python")
        self.assertTrue(python_file["readable"])
        self.assertIn("size_bytes", python_file)
        self.assertIn("modified_at", python_file)

    def test_individual_file_metadata(self):
        response = self.client.get(
            "/api/v1/project/file/metadata",
            params={"path": "main.py"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()["data"]

        self.assertEqual(data["path"], "main.py")
        self.assertEqual(data["name"], "main.py")
        self.assertEqual(data["format"], "Python")
        self.assertEqual(data["category"], "source_code")
        self.assertEqual(data["size_bytes"], (self.root / "main.py").stat().st_size)
        self.assertIsNotNone(data["modified_at"])
        self.assertFalse(data["is_binary"])

    def test_metadata_supports_binary_files(self):
        response = self.client.get(
            "/api/v1/project/file/metadata",
            params={"path": "image.png"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()["data"]

        self.assertEqual(data["category"], "media")
        self.assertEqual(data["extension"], ".png")
        self.assertTrue(data["is_binary"])
        self.assertFalse(data["readable"])

    def test_metadata_rejects_secret_file(self):
        (self.root / ".env").write_text("SECRET=value", encoding="utf-8")

        response = self.client.get(
            "/api/v1/project/file/metadata",
            params={"path": ".env"}
        )

        self.assertEqual(response.status_code, 403)

    def test_metadata_rejects_parent_traversal(self):
        response = self.client.get(
            "/api/v1/project/file/metadata",
            params={"path": "../outside.txt"}
        )

        self.assertEqual(response.status_code, 403)

    def test_metadata_rejects_missing_file(self):
        response = self.client.get(
            "/api/v1/project/file/metadata",
            params={"path": "missing.py"}
        )

        self.assertEqual(response.status_code, 404)

    def test_metadata_requires_active_project(self):
        with patch(
            "bridge.api.routes.get_active_project",
            return_value=None
        ), patch(
            "bridge.project_loader.get_active_project",
            return_value=None
        ):
            response = self.client.get(
                "/api/v1/project/file/metadata",
                params={"path": "main.py"}
            )

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
