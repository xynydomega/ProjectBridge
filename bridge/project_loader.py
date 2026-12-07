from pathlib import Path
from datetime import datetime, timezone
import json
import uuid


PROJECT_REGISTRY = (
    Path(__file__).resolve().parent.parent
    / "config"
    / "projects.json"
)


def validate_project_directory(project_path):
    """Check that the supplied path exists and is a directory."""

    if not project_path:
        return False, "Project path cannot be empty."

    path = Path(project_path).expanduser()

    if not path.exists():
        return False, "Project directory does not exist."

    if not path.is_dir():
        return False, "The selected path is not a directory."

    return True, "Project directory is valid."


def select_project_directory(project_path):
    """Validate and resolve a user-specified project directory."""

    is_valid, message = validate_project_directory(project_path)

    if not is_valid:
        return False, None, message

    selected_path = Path(project_path).expanduser().resolve()

    return True, str(selected_path), "Project directory selected successfully."


def generate_project_id():
    """Generate a unique identifier for a project."""

    return str(uuid.uuid4())


def load_project_registry():
    """Read the saved project registry."""

    if not PROJECT_REGISTRY.exists():
        return {"projects": []}

    with PROJECT_REGISTRY.open("r", encoding="utf-8-sig") as file:
        registry = json.load(file)

    if not isinstance(registry.get("projects"), list):
        raise ValueError("Invalid project registry structure.")

    return registry


def save_project_registry(registry):
    """Save the project registry to disk."""

    PROJECT_REGISTRY.parent.mkdir(parents=True, exist_ok=True)

    with PROJECT_REGISTRY.open("w", encoding="utf-8") as file:
        json.dump(registry, file, indent=4)


def register_project(project_path):
    """Register a valid project and persist its information."""

    is_valid, selected_path, message = select_project_directory(project_path)

    if not is_valid:
        return False, None, message

    try:
        registry = load_project_registry()

        for existing in registry["projects"]:
            if existing["project_root"].casefold() == selected_path.casefold():
                return False, None, "Project is already registered."

        path = Path(selected_path)

        project = {
            "project_id": generate_project_id(),
            "project_name": path.name,
            "project_root": str(path),
            "status": "loaded",
            "loaded_at": datetime.now(timezone.utc).isoformat(),
            "last_scanned": None
        }

        registry["projects"].append(project)
        save_project_registry(registry)

        return True, project, "Project registered and saved successfully."

    except (OSError, ValueError, json.JSONDecodeError) as error:
        return False, None, f"Could not save project: {error}"


def unload_project(project_id):
    """Unload a project without deleting its registry record or files."""

    try:
        registry = load_project_registry()

        for project in registry["projects"]:
            if project["project_id"] == project_id:

                if project["status"] == "unloaded":
                    return False, "Project is already unloaded."

                project["status"] = "unloaded"
                save_project_registry(registry)

                return True, "Project unloaded successfully."

        return False, "Project ID not found."

    except (OSError, ValueError, json.JSONDecodeError) as error:
        return False, f"Could not unload project: {error}"
