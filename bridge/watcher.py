import json
import os
from pathlib import Path
from threading import Lock, Timer

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from bridge.file_reader import is_secret_file
from bridge.project_index import (
    build_project_index,
    save_project_index,
    INDEX_DIRECTORY,
)
from bridge.project_loader import update_project_last_scanned


IGNORED_DIRECTORIES = {
    ".venv", "venv", "env", "__pycache__", ".git",
    "node_modules", ".idea", ".vscode", "dist", "build",
    ".pytest_cache", ".mypy_cache", "indexes",
}

IGNORED_EXTENSIONS = {".pyc", ".pyo", ".log"}

CHANGE_EVENTS = {"created", "modified", "deleted", "moved"}


def make_snapshot(index):
    """Keep only the project structure and file records."""
    return {
        "directories": sorted(index.get("directories", [])),
        "files": sorted(
            index.get("files", []),
            key=lambda item: item.get("path", "")
        ),
    }


def compare_snapshots(previous, current):
    """Identify additions, removals and modifications."""

    old_directories = set(previous.get("directories", []))
    new_directories = set(current.get("directories", []))

    old_files = {
        item["path"]: item
        for item in previous.get("files", [])
    }
    new_files = {
        item["path"]: item
        for item in current.get("files", [])
    }

    added_files = sorted(new_files.keys() - old_files.keys())
    removed_files = sorted(old_files.keys() - new_files.keys())

    modified_files = sorted(
        path
        for path in old_files.keys() & new_files.keys()
        if old_files[path] != new_files[path]
    )

    return {
        "added_directories": sorted(new_directories - old_directories),
        "removed_directories": sorted(old_directories - new_directories),
        "added_files": added_files,
        "removed_files": removed_files,
        "modified_files": modified_files,
    }


class ProjectChangeHandler(FileSystemEventHandler):

    def __init__(self, project_id, project_root, debounce_seconds=1.0):
        self.project_id = project_id
        self.project_root = Path(project_root).resolve()
        self.debounce_seconds = debounce_seconds

        self.snapshot_path = (
            INDEX_DIRECTORY / f"{project_id}.snapshot.json"
        )

        self._timer_lock = Lock()
        self._refresh_lock = Lock()
        self._timer = None

        self.last_changes = None
        self.last_error = None

    def _is_project_path(self, path):
        try:
            target = Path(path).resolve()
            relative = target.relative_to(self.project_root)
        except (ValueError, OSError):
            return False

        if any(
            part.lower() in IGNORED_DIRECTORIES
            for part in relative.parts
        ):
            return False

        if relative.suffix.lower() in IGNORED_EXTENSIONS:
            return False

        if is_secret_file(relative):
            return False

        return True

    def on_any_event(self, event):
        if event.event_type not in CHANGE_EVENTS:
            return

        paths = [event.src_path]

        destination = getattr(event, "dest_path", None)
        if destination:
            paths.append(destination)

        # A move out of an ignored location and into the project
        # must still be detected.
        if not any(self._is_project_path(path) for path in paths):
            return

        self._schedule_refresh()

    def _schedule_refresh(self):
        with self._timer_lock:
            if self._timer is not None:
                self._timer.cancel()

            self._timer = Timer(
                self.debounce_seconds,
                self._refresh_project
            )
            self._timer.daemon = True
            self._timer.start()

    def _write_snapshot(self, snapshot):
        self.snapshot_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary_path = self.snapshot_path.with_suffix(".tmp")

        try:
            with temporary_path.open("w", encoding="utf-8") as file:
                json.dump(snapshot, file, indent=4, ensure_ascii=False)
                file.write("\n")

            temporary_path.replace(self.snapshot_path)

        except OSError:
            if temporary_path.exists():
                temporary_path.unlink()
            raise

    def _read_snapshot(self):
        if not self.snapshot_path.is_file():
            return None

        with self.snapshot_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _refresh_project(self):
        with self._refresh_lock:
            try:
                index = build_project_index(self.project_id)
                current = make_snapshot(index)
                previous = self._read_snapshot()

                # First scan: establish the baseline.
                if previous is None:
                    save_project_index(self.project_id)
                    update_project_last_scanned(self.project_id)
                    self._write_snapshot(current)

                    self.last_changes = None
                    self.last_error = None
                    return

                changes = compare_snapshots(previous, current)

                changed = any(changes.values())

                if not changed:
                    self.last_changes = changes
                    self.last_error = None
                    return

                # Update the index before replacing the baseline.
                save_project_index(self.project_id)
                update_project_last_scanned(self.project_id)
                self._write_snapshot(current)

                self.last_changes = changes
                self.last_error = None

            except Exception as error:
                self.last_error = str(error)

    def initialize_snapshot(self):
        """Create a baseline or detect changes since the previous run."""
        self._refresh_project()

    def cancel_pending(self):
        with self._timer_lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None


class ProjectWatcher:

    def __init__(self, project_id, project_root):
        self.handler = ProjectChangeHandler(
            project_id,
            project_root
        )

        self.observer = Observer()

        self.observer.schedule(
            self.handler,
            str(Path(project_root).resolve()),
            recursive=True
        )

    def start(self):
        self.handler.initialize_snapshot()
        self.observer.start()
        return self

    def stop(self):
        self.handler.cancel_pending()
        self.observer.stop()
        self.observer.join(timeout=5)


def start_project_watcher(project_id, project_root):
    return ProjectWatcher(project_id, project_root).start()
