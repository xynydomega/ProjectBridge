from fastapi import APIRouter, HTTPException, Query

from bridge.project_loader import (
    get_active_project,
    resolve_active_project_path
)
from bridge.api.responses import success_response
from bridge.scanner import traverse_directories
from bridge.scanner import discover_files, capture_file_metadata
from bridge.file_reader import is_secret_file, is_supported_text_file, read_text_file
from bridge.project_hierarchy import build_project_hierarchy

router = APIRouter(
    prefix="/api/v1",
    tags=["Project Access API"]
)


@router.get("/")
def api_status():
    return success_response(
        {
            "service": "Project Bridge",
            "api_version": "v1",
            "status": "online"
        },
        "API is online."
    )


@router.get("/project/active")
def identify_active_project():
    project = get_active_project()

    return success_response(
        {
            "active": project is not None,
            "project": project
        },
        "Active project status retrieved."
    )


@router.get("/project/metadata")
def get_project_metadata():
    project = get_active_project()

    return success_response(
        {
            "active": project is not None,
            "metadata": project
        },
        "Project metadata retrieved."
    )


@router.get("/project/access")
def check_project_access(path: str = Query(default=".")):
    project = get_active_project()

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="No active project."
        )

    allowed, resolved_path, message = resolve_active_project_path(path)

    if not allowed:
        status_code = (
            403
            if "not permitted" in message or "outside" in message
            else 404
        )

        raise HTTPException(
            status_code=status_code,
            detail=message
        )

    return success_response(
        {
            "accessible": True,
            "project_id": project["project_id"],
            "path": path,
            "type": "directory" if resolved_path.is_dir() else "file"
        },
        "Project access granted."
    )


@router.get("/project/directories")
def retrieve_project_directories():
    """Retrieve permitted directories from the active project."""

    project = get_active_project()

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="No active project."
        )

    allowed, resolved_root, message = resolve_active_project_path(".")

    if not allowed:
        status_code = (
            403
            if "not permitted" in message or "outside" in message
            else 404
        )
        raise HTTPException(
            status_code=status_code,
            detail=message
        )

    if not resolved_root.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Active project directory is unavailable."
        )

    directories = traverse_directories(resolved_root)

    return success_response(
        {
            "project_id": project["project_id"],
            "count": len(directories),
            "directories": directories
        },
        "Project directories retrieved."
    )


@router.get("/project/hierarchy")
def retrieve_project_hierarchy():
    """Retrieve the active project's complete permitted hierarchy."""

    project = get_active_project()

    if project is None:
        raise HTTPException(status_code=404, detail="No active project.")

    allowed, root, message = resolve_active_project_path(".")

    if not allowed:
        status_code = (
            403
            if "not permitted" in message or "outside" in message
            else 404
        )
        raise HTTPException(status_code=status_code, detail=message)

    if not root.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Active project directory is unavailable."
        )

    hierarchy = build_project_hierarchy(
        root,
        project.get("project_name") or root.name
    )

    return success_response(
        {
            "project_id": project["project_id"],
            "project_name": project.get("project_name") or root.name,
            "hierarchy": hierarchy,
        },
        "Project hierarchy retrieved."
    )

@router.get("/project/files")
def retrieve_project_files():
    """List project files that can safely be exposed to the chatbot."""

    project = get_active_project()

    if project is None:
        raise HTTPException(status_code=404, detail="No active project.")

    allowed, root, message = resolve_active_project_path(".")

    if not allowed:
        status_code = 403 if "not permitted" in message or "outside" in message else 404
        raise HTTPException(status_code=status_code, detail=message)

    metadata = {
        item["path"]: item
        for item in capture_file_metadata(root)
    }

    files = []

    for relative_path in discover_files(root):
        file_path = root / relative_path

        # Exclude credentials and private material, not ordinary project files.
        if is_secret_file(file_path):
            continue

        info = metadata.get(relative_path, {})

        files.append({
            "path": relative_path,
            "size_bytes": info.get("size_bytes"),
            "modified_at": info.get("modified_at"),
            "readable": is_supported_text_file(file_path),
        })

    return success_response(
        {
            "project_id": project["project_id"],
            "count": len(files),
            "files": files,
        },
        "Project files retrieved."
    )


@router.get("/project/file")
def retrieve_project_file(path: str = Query(..., min_length=1)):
    """Read one permitted text file so the chatbot can inspect its contents."""

    project = get_active_project()

    if project is None:
        raise HTTPException(status_code=404, detail="No active project.")

    allowed, resolved_path, message = resolve_active_project_path(path)

    if not allowed:
        status_code = 403 if "not permitted" in message or "outside" in message else 404
        raise HTTPException(status_code=status_code, detail=message)

    if not resolved_path.is_file():
        raise HTTPException(status_code=404, detail="Requested path is not a file.")

    if is_secret_file(resolved_path):
        raise HTTPException(
            status_code=403,
            detail="File access is blocked because it may contain secrets."
        )

    if not is_supported_text_file(resolved_path):
        raise HTTPException(
            status_code=415,
            detail="Unsupported file type. This reader supports text files."
        )

    result = read_text_file(resolved_path)

    if not result["success"]:
        error_message = result["error"] or "File could not be read."

        if "1 MiB size limit" in error_message:
            status_code = 413
        elif "secret" in error_message.lower():
            status_code = 403
        elif "does not exist" in error_message.lower():
            status_code = 404
        elif "Permission denied" in error_message:
            status_code = 403
        else:
            status_code = 422

        raise HTTPException(status_code=status_code, detail=error_message)

    return success_response(
        {
            "project_id": project["project_id"],
            "path": path,
            "encoding": result["encoding"],
            "content": result["content"],
        },
        "Project file retrieved."
    )
