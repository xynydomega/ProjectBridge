import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bridge.project_loader import select_active_project_file


class FileSelectionTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name).resolve()
        nested = self.root / "src" / "components"
        nested.mkdir(parents=True)
        (nested / "example.py").write_text(
            "print('selected')", encoding="utf-8"
        )
        (self.root / "docs").mkdir()

        self.project = {
            "project_id": "selection-test",
            "project_root": str(self.root),
        }
        self.project_patch = patch(
            "bridge.project_loader.get_active_project",
            return_value=self.project,
        )
        self.project_patch.start()

    def tearDown(self):
        self.project_patch.stop()
        self.temp_dir.cleanup()

    def test_selects_nested_file_by_relative_path(self):
        allowed, selected, message = select_active_project_file(
            "src/components/example.py"
        )
        self.assertTrue(allowed, message)
        self.assertEqual(selected, self.root / "src/components/example.py")

    def test_rejects_directory(self):
        allowed, selected, message = select_active_project_file("docs")
        self.assertFalse(allowed)
        self.assertIsNone(selected)
        self.assertEqual(message, "Requested path is not a file.")

    def test_rejects_missing_file(self):
        allowed, selected, message = select_active_project_file("missing.py")
        self.assertFalse(allowed)
        self.assertIsNone(selected)

    def test_rejects_parent_traversal(self):
        allowed, selected, message = select_active_project_file("../outside.py")
        self.assertFalse(allowed)
        self.assertIsNone(selected)

    def test_rejects_absolute_path(self):
        allowed, selected, message = select_active_project_file(
            str(self.root / "src" / "components" / "example.py")
        )
        self.assertFalse(allowed)
        self.assertIsNone(selected)

    def test_rejects_selection_without_active_project(self):
        with patch(
            "bridge.project_loader.get_active_project",
            return_value=None,
        ):
            allowed, selected, message = select_active_project_file(
                "src/components/example.py"
            )
        self.assertFalse(allowed)
        self.assertIsNone(selected)


if __name__ == "__main__":
    unittest.main()
