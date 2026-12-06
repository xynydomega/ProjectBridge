from pathlib import Path


def validate_project_directory(project_path):
    """
    Validate that a project path exists and points to a directory.

    Returns:
        tuple: (is_valid, message)
    """

    if not project_path:
        return False, "Project path cannot be empty."

    path = Path(project_path).expanduser()

    if not path.exists():
        return False, "Project directory does not exist."

    if not path.is_dir():
        return False, "The selected path is not a directory."

    return True, "Project directory is valid."
