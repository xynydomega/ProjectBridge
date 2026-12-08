import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from bridge.watcher import ProjectChangeHandler, ProjectWatcher


class ProjectWatcherTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.temp_dir.name)

        self.handler = ProjectChangeHandler(
            "test-project-001",
            self.project_root,
            debounce_seconds=0.05
        )

    def tearDown(self):
        self.handler.cancel_pending()
        self.temp_dir.cleanup()

    def make_event(self, event_type, src_path, dest_path=None):
        return SimpleNamespace(
            event_type=event_type,
            src_path=str(src_path),
            dest_path=str(dest_path) if dest_path else None
        )

    def test_relevant_file_event_schedules_refresh(self):
        file_path = self.project_root / "main.py"

        with patch.object(self.handler, "_schedule_refresh") as schedule:
            self.handler.on_any_event(
                self.make_event("created", file_path)
            )

        schedule.assert_called_once()

    def test_ignored_directory_event_does_not_schedule_refresh(self):
        file_path = self.project_root / ".venv" / "module.py"

        with patch.object(self.handler, "_schedule_refresh") as schedule:
            self.handler.on_any_event(
                self.make_event("created", file_path)
            )

        schedule.assert_not_called()

    def test_secret_file_event_does_not_schedule_refresh(self):
        file_path = self.project_root / ".env"

        with patch.object(self.handler, "_schedule_refresh") as schedule:
            self.handler.on_any_event(
                self.make_event("modified", file_path)
            )

        schedule.assert_not_called()

    def test_moved_file_checks_destination(self):
        old_path = self.project_root / ".venv" / "module.py"
        new_path = self.project_root / "src" / "module.py"

        with patch.object(self.handler, "_schedule_refresh") as schedule:
            self.handler.on_any_event(
                self.make_event("moved", old_path, new_path)
            )

        schedule.assert_called_once()

    def test_unrelated_event_type_is_ignored(self):
        file_path = self.project_root / "main.py"

        with patch.object(self.handler, "_schedule_refresh") as schedule:
            self.handler.on_any_event(
                self.make_event("opened", file_path)
            )

        schedule.assert_not_called()

    def test_refresh_saves_index_and_updates_timestamp(self):
        with patch(
            "bridge.watcher.build_project_index",
            return_value={"directories": [], "files": []}
        ), patch.object(
            self.handler, "_read_snapshot", return_value=None
        ), patch(
            "bridge.watcher.save_project_index"
        ) as save_index, patch(
            "bridge.watcher.update_project_last_scanned"
        ) as update_timestamp:

            self.handler._refresh_project()

        save_index.assert_called_once_with("test-project-001")
        update_timestamp.assert_called_once_with("test-project-001")

    def test_watcher_starts_and_stops(self):
        watcher = ProjectWatcher(
            "test-project-001",
            self.project_root
        )

        watcher.start()

        try:
            self.assertTrue(watcher.observer.is_alive())
        finally:
            watcher.stop()

        self.assertFalse(watcher.observer.is_alive())


if __name__ == "__main__":
    unittest.main()
