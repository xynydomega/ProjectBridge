from pathlib import Path

from bridge.scanner import traverse_directories, discover_files
from bridge.file_reader import is_secret_file, is_supported_text_file


def build_project_hierarchy(project_root, project_name):
    """Build a nested, safe hierarchy of project directories and files."""

    root = Path(project_root).resolve()

    root_node = {
        "name": project_name or root.name,
        "type": "directory",
        "path": ".",
        "children": [],
    }

    directory_nodes = {".": root_node}

    # Create directory nodes, preserving empty directories.
    directories = traverse_directories(root)

    permitted_directories = []

    for relative_path in directories:
        directory_path = root / relative_path

        if is_secret_file(directory_path):
            continue

        permitted_directories.append(relative_path)

    for relative_path in sorted(
        permitted_directories,
        key=lambda value: (value.count("/"), value.casefold())
    ):
        directory_path = root / relative_path
        parent_path = Path(relative_path).parent.as_posix()

        if parent_path == ".":
            parent_path = "."

        parent = directory_nodes.get(parent_path)

        # Do not expose descendants of excluded directories.
        if parent is None:
            continue

        node = {
            "name": directory_path.name,
            "type": "directory",
            "path": relative_path,
            "children": [],
        }

        directory_nodes[relative_path] = node
        parent["children"].append(node)

    # Add permitted files.
    for relative_path in discover_files(root):
        file_path = root / relative_path

        if is_secret_file(file_path):
            continue

        parent_path = Path(relative_path).parent.as_posix()

        if parent_path == ".":
            parent_path = "."

        parent = directory_nodes.get(parent_path)

        if parent is None:
            continue

        parent["children"].append({
            "name": file_path.name,
            "type": "file",
            "path": relative_path,
            "readable": is_supported_text_file(file_path),
        })

    # Sort directories before files, alphabetically within each group.
    def sort_children(node):
        node["children"].sort(
            key=lambda child: (
                child["type"] != "directory",
                child["name"].casefold()
            )
        )

        for child in node["children"]:
            if child["type"] == "directory":
                sort_children(child)

    sort_children(root_node)

    return root_node
