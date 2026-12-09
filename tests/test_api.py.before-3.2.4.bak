import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from bridge.main import app


class ProjectBridgeAPITests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.temp_dir.name)

        (self.project_root / "README.md").write_text(
            "# Test Project",
            encoding="utf-8"
        )

        self.project = {
            "project_id": "test-project-001",
            "project_name": "TestProject",
            "project_root": str(self.project_root),
            "status": "loaded",
            "loaded_at": "2026-12-07T00:00:00+00:00",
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
        self.temp_dir.cleanup()

    def test_api_status(self):
        response = self.client.get("/api/v1/")

        self.assertEqual(response.status_code, 200)

        body = response.json()

        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["service"], "Project Bridge")

    def test_active_project_identification(self):
        response = self.client.get("/api/v1/project/active")

        self.assertEqual(response.status_code, 200)

        data = response.json()["data"]

        self.assertTrue(data["active"])
        self.assertEqual(
            data["project"]["project_id"],
            "test-project-001"
        )

    def test_project_metadata(self):
        response = self.client.get("/api/v1/project/metadata")

        self.assertEqual(response.status_code, 200)

        body = response.json()
        metadata = body["data"]["metadata"]

        required_fields = [
            "project_id",
            "project_name",
            "project_root",
            "status",
            "loaded_at",
            "last_scanned",
            "exists"
        ]

        for field in required_fields:
            self.assertIn(field, metadata)

        self.assertTrue(metadata["exists"])

    def test_project_root_access(self):
        response = self.client.get(
            "/api/v1/project/access",
            params={"path": "."}
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])

    def test_existing_project_file_access(self):
        response = self.client.get(
            "/api/v1/project/access",
            params={"path": "README.md"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()["data"]

        self.assertTrue(data["accessible"])
        self.assertEqual(data["type"], "file")

    def test_parent_directory_traversal_rejected(self):
        response = self.client.get(
            "/api/v1/project/access",
            params={"path": ".."}
        )

        self.assertEqual(response.status_code, 403)

        body = response.json()

        self.assertFalse(body["success"])
        self.assertIsNotNone(body["error"])

    def test_missing_file_rejected(self):
        response = self.client.get(
            "/api/v1/project/access",
            params={"path": "missing.txt"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.json()["success"])

    def test_absolute_path_rejected(self):
        response = self.client.get(
            "/api/v1/project/access",
            params={"path": str(self.project_root)}
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(response.json()["success"])

    def test_no_active_project(self):
        with patch(
            "bridge.api.routes.get_active_project",
            return_value=None
        ), patch(
            "bridge.project_loader.get_active_project",
            return_value=None
        ):
            response = self.client.get("/api/v1/project/active")

        self.assertEqual(response.status_code, 200)

        data = response.json()["data"]

        self.assertFalse(data["active"])
        self.assertIsNone(data["project"])

    def test_access_without_active_project(self):
        with patch(
            "bridge.api.routes.get_active_project",
            return_value=None
        ):
            response = self.client.get(
                "/api/v1/project/access",
                params={"path": "."}
            )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.json()["success"])


    def test_directory_retrieval(self):
        (self.project_root / "src" / "components").mkdir(
            parents=True
        )
        (self.project_root / "docs").mkdir()
        (self.project_root / ".venv" / "hidden").mkdir(
            parents=True
        )
        (self.project_root / ".git" / "hidden").mkdir(
            parents=True
        )

        response = self.client.get(
            "/api/v1/project/directories"
        )

        self.assertEqual(response.status_code, 200)

        body = response.json()
        data = body["data"]

        self.assertTrue(body["success"])
        self.assertEqual(data["project_id"], "test-project-001")
        self.assertEqual(
            data["directories"],
            ["docs", "src", "src/components"]
        )
        self.assertEqual(data["count"], 3)

    def test_directory_retrieval_empty_project(self):
        response = self.client.get(
            "/api/v1/project/directories"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()["data"]

        self.assertEqual(data["directories"], [])
        self.assertEqual(data["count"], 0)

    def test_directory_retrieval_without_active_project(self):
        with patch(
            "bridge.api.routes.get_active_project",
            return_value=None
        ), patch(
            "bridge.project_loader.get_active_project",
            return_value=None
        ):
            response = self.client.get(
                "/api/v1/project/directories"
            )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.json()["success"])



    def test_file_listing(self):
        (self.project_root / "src").mkdir()
        (self.project_root / "src" / "main.py").write_text(
            "print('hello')", encoding="utf-8"
        )
        (self.project_root / ".env").write_text(
            "SECRET=value", encoding="utf-8"
        )
        (self.project_root / "secrets").mkdir()
        (self.project_root / "secrets" / "token.txt").write_text(
            "hidden", encoding="utf-8"
        )

        response = self.client.get("/api/v1/project/files")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        data = body["data"]

        self.assertTrue(body["success"])
        paths = [item["path"] for item in data["files"]]

        self.assertIn("README.md", paths)
        self.assertIn("src/main.py", paths)
        self.assertNotIn(".env", paths)
        self.assertNotIn("secrets/token.txt", paths)
        self.assertEqual(data["count"], len(data["files"]))

    def test_file_retrieval(self):
        (self.project_root / "example.py").write_text(
            "answer = 42", encoding="utf-8"
        )

        response = self.client.get(
            "/api/v1/project/file",
            params={"path": "example.py"}
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]

        self.assertEqual(data["path"], "example.py")
        self.assertEqual(data["content"], "answer = 42")
        self.assertEqual(data["encoding"], "UTF-8")

    def test_secret_file_retrieval_rejected(self):
        (self.project_root / ".env").write_text(
            "SECRET=value", encoding="utf-8"
        )

        response = self.client.get(
            "/api/v1/project/file",
            params={"path": ".env"}
        )

        self.assertEqual(response.status_code, 403)

    def test_unsupported_file_retrieval_rejected(self):
        (self.project_root / "image.png").write_bytes(b"binary data")

        response = self.client.get(
            "/api/v1/project/file",
            params={"path": "image.png"}
        )

        self.assertEqual(response.status_code, 415)

    def test_file_retrieval_rejects_directory(self):
        (self.project_root / "documents").mkdir()

        response = self.client.get(
            "/api/v1/project/file",
            params={"path": "documents"}
        )

        self.assertEqual(response.status_code, 404)

    def test_file_retrieval_rejects_missing_file(self):
        response = self.client.get(
            "/api/v1/project/file",
            params={"path": "missing.py"}
        )

        self.assertEqual(response.status_code, 404)

    def test_file_retrieval_rejects_parent_traversal(self):
        response = self.client.get(
            "/api/v1/project/file",
            params={"path": "../outside.txt"}
        )

        self.assertEqual(response.status_code, 403)

    def test_file_listing_without_active_project(self):
        with patch(
            "bridge.api.routes.get_active_project", return_value=None
        ), patch(
            "bridge.project_loader.get_active_project", return_value=None
        ):
            response = self.client.get("/api/v1/project/files")

        self.assertEqual(response.status_code, 404)

    def test_file_retrieval_without_active_project(self):
        with patch(
            "bridge.api.routes.get_active_project", return_value=None
        ), patch(
            "bridge.project_loader.get_active_project", return_value=None
        ):
            response = self.client.get(
                "/api/v1/project/file",
                params={"path": "README.md"}
            )

        self.assertEqual(response.status_code, 404)



    def test_project_hierarchy_retrieval(self):
        (self.project_root / "src" / "components").mkdir(
            parents=True
        )
        (self.project_root / "docs" / "empty").mkdir(
            parents=True
        )
        (self.project_root / "src" / "main.py").write_text(
            "print('hello')", encoding="utf-8"
        )
        (self.project_root / "src" / "components" / "button.py").write_text(
            "class Button: pass", encoding="utf-8"
        )

        (self.project_root / "secrets").mkdir()
        (self.project_root / "secrets" / "token.txt").write_text(
            "hidden", encoding="utf-8"
        )

        response = self.client.get("/api/v1/project/hierarchy")

        self.assertEqual(response.status_code, 200)

        body = response.json()
        data = body["data"]
        hierarchy = data["hierarchy"]

        self.assertTrue(body["success"])
        self.assertEqual(data["project_id"], "test-project-001")
        self.assertEqual(hierarchy["type"], "directory")
        self.assertEqual(hierarchy["path"], ".")
        self.assertEqual(hierarchy["name"], "TestProject")

        root_children = {
            child["name"]: child
            for child in hierarchy["children"]
        }

        self.assertIn("README.md", root_children)
        self.assertIn("src", root_children)
        self.assertIn("docs", root_children)
        self.assertNotIn("secrets", root_children)

        docs = root_children["docs"]
        self.assertEqual(docs["children"][0]["name"], "empty")
        self.assertEqual(docs["children"][0]["children"], [])

        src = root_children["src"]
        src_children = {
            child["name"]: child
            for child in src["children"]
        }

        self.assertIn("main.py", src_children)
        self.assertIn("components", src_children)

        components = src_children["components"]
        self.assertEqual(
            components["children"][0]["path"],
            "src/components/button.py"
        )

        self.assertTrue(src_children["main.py"]["readable"])

    def test_project_hierarchy_empty_project(self):
        (self.project_root / "README.md").unlink()

        response = self.client.get("/api/v1/project/hierarchy")

        self.assertEqual(response.status_code, 200)

        hierarchy = response.json()["data"]["hierarchy"]

        self.assertEqual(hierarchy["type"], "directory")
        self.assertEqual(hierarchy["children"], [])

    def test_project_hierarchy_without_active_project(self):
        with patch(
            "bridge.api.routes.get_active_project", return_value=None
        ), patch(
            "bridge.project_loader.get_active_project", return_value=None
        ):
            response = self.client.get("/api/v1/project/hierarchy")

        self.assertEqual(response.status_code, 404)



if __name__ == "__main__":
    unittest.main()
