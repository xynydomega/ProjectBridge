from bridge.project_loader import load_project_registry


def get_project_metadata(project_id):
    """Retrieve existing metadata for a registered project."""
    registry = load_project_registry()

    for project in registry.get("projects", []):
        if project.get("project_id") == project_id:
            return {
                "project_id": project["project_id"],
                "project_name": project["project_name"],
                "project_root": project["project_root"],
            }

    raise ValueError(f"Project not found: {project_id}")

from bridge.scanner import traverse_directories


def get_directory_structure(project_id):
    """Retrieve all discovered directories for a registered project."""
    metadata = get_project_metadata(project_id)
    return traverse_directories(metadata["project_root"])

def get_file_records(project_id):
    """Build classified records for every discovered project file."""
    from bridge.scanner import discover_files, capture_file_metadata
    from bridge.file_identifier import (
        identify_file_category,
        identify_programming_language,
        identify_configuration_format,
    )

    metadata = get_project_metadata(project_id)
    project_root = metadata["project_root"]

    file_metadata = {
        item["path"]: item
        for item in capture_file_metadata(project_root)
    }

    records = []

    generated_index_paths = {
        f"indexes/{project_id}.json",
        f"indexes/{project_id}.tmp",
    }

    for relative_path in discover_files(project_root):
        if relative_path in generated_index_paths:
            continue

        file_info = file_metadata[relative_path]

        records.append({
            "path": relative_path,
            "category": identify_file_category(relative_path),
            "language": identify_programming_language(relative_path),
            "configuration_format": identify_configuration_format(relative_path),
            "size_bytes": file_info["size_bytes"],
            "modified_at": file_info["modified_at"],
            "error": file_info["error"],
        })

    return records

import json
from datetime import datetime, timezone
from pathlib import Path


INDEX_DIRECTORY = Path(__file__).resolve().parent.parent / "indexes"


def build_project_index(project_id):
    """Build the complete structured index for a registered project."""
    metadata = get_project_metadata(project_id)

    return {
        "schema_version": 1,
        "indexed_at": datetime.now(timezone.utc).isoformat(),
        "project": metadata,
        "directories": get_directory_structure(project_id),
        "files": get_file_records(project_id),
    }


def save_project_index(project_id):
    """Save a project's index as a persistent JSON file."""
    INDEX_DIRECTORY.mkdir(parents=True, exist_ok=True)

    index = build_project_index(project_id)
    index_path = INDEX_DIRECTORY / f"{project_id}.json"
    temporary_path = index_path.with_suffix(".tmp")

    try:
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(index, file, indent=4, ensure_ascii=False)
            file.write("\n")

        temporary_path.replace(index_path)

    except OSError:
        if temporary_path.exists():
            temporary_path.unlink()
        raise

    return index_path


def load_project_index(project_id):
    """Load a project's previously saved index from disk."""
    get_project_metadata(project_id)

    index_path = INDEX_DIRECTORY / f"{project_id}.json"

    if not index_path.is_file():
        raise FileNotFoundError(
            f"No saved index exists for project: {project_id}"
        )

    with index_path.open("r", encoding="utf-8") as file:
        index = json.load(file)

    if index.get("project", {}).get("project_id") != project_id:
        raise ValueError("Index project ID does not match the requested project.")

    return index

