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
    """Register or load a project and make it the only active project."""

    is_valid, selected_path, message = select_project_directory(project_path)

    if not is_valid:
        return False, None, message

    try:
        registry = load_project_registry()

        selected_project = None

        for project in registry["projects"]:
            if project["project_root"].casefold() == selected_path.casefold():
                selected_project = project
                break

        if selected_project is None:
            path = Path(selected_path)

            selected_project = {
                "project_id": generate_project_id(),
                "project_name": path.name,
                "project_root": str(path),
                "status": "unloaded",
                "loaded_at": datetime.now(timezone.utc).isoformat(),
                "last_scanned": None
            }

            registry["projects"].append(selected_project)

        for project in registry["projects"]:
            project["status"] = (
                "loaded"
                if project["project_id"] == selected_project["project_id"]
                else "unloaded"
            )

        save_project_registry(registry)

        return True, selected_project, "Project loaded successfully."

    except (OSError, ValueError, json.JSONDecodeError) as error:
        return False, None, f"Could not load project: {error}"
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
def get_active_project():
    """Retrieve the currently loaded project."""

    registry = load_project_registry()

    loaded_projects = [
        project
        for project in registry["projects"]
        if project.get("status") == "loaded"
    ]

    if not loaded_projects:
        return None

    if len(loaded_projects) > 1:
        raise ValueError(
            "More than one project is marked as loaded."
        )

    project = loaded_projects[0]

    project_path = Path(
        project["project_root"]
    ).expanduser().resolve()

    if not project_path.is_dir():
        return None

    return {
        "project_id": project["project_id"],
        "project_name": project["project_name"],
        "project_root": str(project_path),
        "status": project["status"],
        "loaded_at": project.get("loaded_at"),
        "last_scanned": project.get("last_scanned"),
        "exists": project_path.is_dir()
    }




def resolve_active_project_path(relative_path="."):
    """Resolve a path while restricting access to the active project."""

    project = get_active_project()

    if project is None:
        return False, None, "No active project."

    root = Path(project["project_root"]).resolve()

    if not root.is_dir():
        return False, None, "Active project directory is unavailable."

    try:
        requested = Path(relative_path)

        if requested.is_absolute():
            return False, None, "Absolute paths are not permitted."

        if ".." in requested.parts:
            return False, None, "Parent-directory traversal is not permitted."

        target = (root / requested).resolve(strict=True)

        try:
            target.relative_to(root)
        except ValueError:
            return False, None, "Requested path is outside the active project."

        return True, target, "Project access granted."

    except FileNotFoundError:
        return False, None, "Requested path does not exist."

    except (OSError, ValueError) as error:
        return False, None, f"Path validation failed: {error}"


def update_project_last_scanned(project_id):
    """Record when the active project's index was last refreshed."""
    registry = load_project_registry()
    timestamp = datetime.now(timezone.utc).isoformat()

    for project in registry["projects"]:
        if project.get("project_id") == project_id:
            project["last_scanned"] = timestamp
            save_project_registry(registry)
            return timestamp

    raise ValueError("Project not found in the project registry.")

def select_active_project_file(relative_path):
    """Select an existing file using a path relative to the active project."""
    allowed, target, message = resolve_active_project_path(relative_path)

    if not allowed:
        return False, None, message

    if not target.is_file():
        return False, None, "Requested path is not a file."

    return True, target, "Project file selected."

