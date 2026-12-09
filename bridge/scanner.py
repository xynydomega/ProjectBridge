from pathlib import Path
from datetime import datetime, timezone
import os


EXCLUDED_DIRECTORIES = {
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".git",
    "node_modules",
    ".idea",
    ".vscode",
    "dist",
    "build",
    ".pytest_cache",
    ".mypy_cache",
}


EXCLUDED_FILE_EXTENSIONS = {
    ".pyc",
    ".pyo",
    ".log",
}


def validate_project_root(project_root):
    root = Path(project_root).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError("Project root must be an existing directory.")

    return root


def traverse_directories(project_root):
    """Discover project directories, excluding symlinks."""

    root = validate_project_root(project_root)
    directories = []

    for current_path, directory_names, _ in os.walk(
        root,
        followlinks=False
    ):
        current_directory = Path(current_path)

        directory_names[:] = sorted(
            name
            for name in directory_names
            if name.lower() not in EXCLUDED_DIRECTORIES
            and not (current_directory / name).is_symlink()
        )

        for directory_name in directory_names:
            directory_path = current_directory / directory_name
            relative_path = directory_path.relative_to(root)
            directories.append(relative_path.as_posix())

    return directories


def discover_files(project_root):
    """Discover project files, excluding symlinks."""

    root = validate_project_root(project_root)
    files = []

    for current_path, directory_names, file_names in os.walk(
        root,
        followlinks=False
    ):
        current_directory = Path(current_path)

        directory_names[:] = sorted(
            name
            for name in directory_names
            if name.lower() not in EXCLUDED_DIRECTORIES
            and not (current_directory / name).is_symlink()
        )

        for file_name in sorted(file_names):
            file_path = current_directory / file_name

            if file_path.is_symlink():
                continue

            if file_path.suffix.lower() in EXCLUDED_FILE_EXTENSIONS:
                continue

            relative_path = file_path.relative_to(root)
            files.append(relative_path.as_posix())

    return files


def capture_file_metadata(project_root):
    """
    Capture metadata for discovered files.

    If a file cannot be accessed, record the error and continue.
    Never reads or modifies file contents.
    """

    root = validate_project_root(project_root)
    file_metadata = []

    for relative_path in discover_files(root):
        file_path = root / relative_path

        try:
            file_stats = file_path.stat()

            file_metadata.append({
                "path": relative_path,
                "size_bytes": file_stats.st_size,
                "modified_at": datetime.fromtimestamp(
                    file_stats.st_mtime,
                    tz=timezone.utc
                ).isoformat(),
                "error": None
            })

        except OSError as error:
            file_metadata.append({
                "path": relative_path,
                "size_bytes": None,
                "modified_at": None,
                "error": str(error)
            })

    return file_metadata


def capture_single_file_metadata(file_path, relative_path=None):
    """Capture metadata for one file without reading its contents."""

    path = Path(file_path)

    try:
        file_stats = path.stat()

        return {
            "path": relative_path or path.name,
            "size_bytes": file_stats.st_size,
            "modified_at": datetime.fromtimestamp(
                file_stats.st_mtime,
                tz=timezone.utc
            ).isoformat(),
            "error": None
        }

    except OSError as error:
        return {
            "path": relative_path or path.name,
            "size_bytes": None,
            "modified_at": None,
            "error": str(error)
        }

