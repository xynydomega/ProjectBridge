from pathlib import Path
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from html import escape as html_escape
from urllib.parse import quote

from bridge.project_loader import (
    get_active_project,
    resolve_active_project_path,
    select_active_project_file,
    register_project,
)
from bridge.api.responses import success_response
from bridge.scanner import traverse_directories
from bridge.scanner import discover_files, capture_file_metadata, capture_single_file_metadata
from bridge.file_reader import is_secret_file, is_supported_text_file, validate_readable_file, read_text_file, read_text_file_chunk
from bridge.project_hierarchy import build_project_hierarchy
from bridge.watcher import start_project_watcher
from bridge.file_identifier import ( FILE_CATEGORIES, detect_file_extension, identify_file_category, identify_programming_language, identify_configuration_format, is_binary_file)

router = APIRouter(
    prefix="/api/v1",
    tags=["Project Access API"]
)

def _html_page(request, title, description, body):
    """Render a complete, independently indexable HTML page."""

    forwarded_host = request.headers.get("x-forwarded-host")
    forwarded_proto = request.headers.get("x-forwarded-proto", "https")

    base_url = (
        f"{forwarded_proto}://{forwarded_host}"
        if forwarded_host
        else str(request.base_url).rstrip("/")
    )
    canonical = base_url + request.url.path

    return HTMLResponse(
        content=f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html_escape(title)}</title>
<meta name="description" content="{html_escape(description)}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{html_escape(canonical, quote=True)}">
<style>
body {{ max-width: 1100px; margin: 40px auto; padding: 0 20px;
       font-family: system-ui, sans-serif; line-height: 1.6; color: #222; }}
a {{ color: #1769aa; text-decoration: none; }}
a:hover {{ text-decoration: underline; }}
nav {{ margin-bottom: 24px; }}
li {{ margin: 7px 0; }}
pre {{ overflow-x: auto; padding: 20px; background: #f4f4f4;
       border-radius: 8px; white-space: pre; }}
code {{ font-family: Consolas, monospace; }}
small {{ color: #666; }}
</style>
</head>
<body>
{body}
</body>
</html>"""
    )


@router.get("/browse", response_class=HTMLResponse)
@router.get("/browse/", response_class=HTMLResponse)
@router.get("/browse/{relative_path:path}", response_class=HTMLResponse)
def browse_project_folder(request: Request, relative_path: str = "."):
    """Serve an indexable HTML page for a project directory."""

    project = get_active_project()
    if project is None:
        raise HTTPException(status_code=404, detail="No active project.")

    allowed, folder, message = resolve_active_project_path(relative_path)
    if not allowed:
        status = 403 if "not permitted" in message or "outside" in message else 404
        raise HTTPException(status_code=status, detail=message)

    if not folder.is_dir():
        raise HTTPException(status_code=404, detail="Requested path is not a folder.")

    root = Path(project["project_root"]).resolve()
    project_name = project.get("project_name") or root.name
    hierarchy = build_project_hierarchy(root, project_name)
    normalized = Path(relative_path).as_posix()

    def find_node(node):
        if node.get("path") == normalized:
            return node
        for child in node.get("children", []):
            found = find_node(child)
            if found is not None:
                return found
        return None

    current = find_node(hierarchy)
    if current is None or current.get("type") != "directory":
        raise HTTPException(status_code=404, detail="Folder is not in the permitted hierarchy.")

    links = []

    if normalized != ".":
        parent = Path(normalized).parent.as_posix()
        parent_url = (
            "/api/v1/browse/"
            if parent == "."
            else "/api/v1/browse/" + quote(parent, safe="/") + "/"
        )
        links.append(f'<li><a href="{parent_url}">.. (Parent folder)</a></li>')

    for child in current.get("children", []):
        child_path = child["path"]
        name = html_escape(child["name"])

        if child["type"] == "directory":
            href = "/api/v1/browse/" + quote(child_path, safe="/") + "/"
            links.append(f'<li>?? <a href="{href}">{name}/</a></li>')
        elif child["type"] == "file":
            href = "/api/v1/source/" + quote(child_path, safe="/")
            availability = (
                ""
                if child.get("readable")
                else " <small>(preview unavailable)</small>"
            )
            links.append(
                f'<li>?? <a href="{href}">{name}</a>{availability}</li>'
            )


    breadcrumbs = ['<a href="/api/v1/browse/">Project root</a>']
    if normalized != ".":
        current_path = ""
        for part in Path(normalized).parts:
            current_path = f"{current_path}/{part}".strip("/")
            href = "/api/v1/browse/" + quote(current_path, safe="/") + "/"
            breadcrumbs.append(f'<a href="{href}">{html_escape(part)}</a>')

    body = f"""
<header>
<h1>{html_escape(project_name)}</h1>
<nav>{' / '.join(breadcrumbs)}</nav>
</header>
<main>
<h2>{html_escape(current['name'])}/</h2>
<ul>{''.join(links) if links else '<li>This folder is empty.</li>'}</ul>
</main>
<footer><small>Project Bridge ? Live project directory</small></footer>
"""

    return _html_page(
        request,
        f"{current['name']} | {project_name}",
        f"Files and folders inside {current['name']} in {project_name}.",
        body
    )


@router.get("/source/{relative_path:path}", response_class=HTMLResponse)
def browse_project_file(request: Request, relative_path: str):
    """Give every permitted project file its own HTML URL."""

    project = get_active_project()
    if project is None:
        raise HTTPException(status_code=404, detail="No active project.")

    allowed, resolved_path, message = resolve_active_project_path(relative_path)

    if not allowed:
        status = 403 if "not permitted" in message or "outside" in message else 404
        raise HTTPException(status_code=status, detail=message)

    if not resolved_path.is_file() or is_secret_file(resolved_path):
        raise HTTPException(status_code=404, detail="File is not available.")

    project_name = project.get("project_name") or "Project"
    filename = resolved_path.name
    parent = Path(relative_path).parent.as_posix()

    parent_url = (
        "/api/v1/browse/"
        if parent == "."
        else "/api/v1/browse/" + quote(parent, safe="/") + "/"
    )

    result = read_text_file(resolved_path)

    if result.get("success"):
        content = html_escape(result.get("content") or "")
        language = html_escape(resolved_path.suffix.lstrip(".") or "text")

        body = f"""
<header>
<nav><a href="/api/v1/browse/">Project root</a> /
<a href="{parent_url}">Parent folder</a></nav>
<h1>{html_escape(filename)}</h1>
<p><small>{html_escape(relative_path)} | {html_escape(project_name)}</small></p>
</header>
<main>
<pre><code class="language-{language}">{content}</code></pre>
</main>
"""
    else:
        size = resolved_path.stat().st_size
        reason = html_escape(result.get("error") or "Preview unavailable.")

        body = f"""
<header>
<nav><a href="/api/v1/browse/">Project root</a> /
<a href="{parent_url}">Parent folder</a></nav>
<h1>{html_escape(filename)}</h1>
<p><small>{html_escape(relative_path)} | {html_escape(project_name)}</small></p>
</header>
<main>
<p>This file has its own URL, but its contents cannot be displayed as text.</p>
<p>File size: {size:,} bytes</p>
<p>Reason: {reason}</p>
</main>
"""

    return _html_page(
        request,
        f"{filename} | {project_name}",
        f"Project file {relative_path} in {project_name}.",
        body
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


@router.get("/project/pick")
def pick_and_load_project(request: Request):
    """Open a native Windows folder picker and load the selected project."""

    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)

        project_path = filedialog.askdirectory(
            parent=root,
            title="Select a Project Folder"
        )

        root.destroy()

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not open the folder picker: {exc}"
        )

    if not project_path:
        return success_response(
            {"cancelled": True},
            "Folder selection cancelled."
        )

    success, project, message = register_project(project_path)

    if not success:
        raise HTTPException(status_code=400, detail=message)

    previous_watcher = getattr(
        request.app.state, "project_watcher", None
    )

    if previous_watcher is not None:
        previous_watcher.stop()

    watcher = start_project_watcher(
        project["project_id"],
        project["project_root"]
    )
    request.app.state.project_watcher = watcher

    return success_response(
        {"cancelled": False, "project": project},
        "Project loaded successfully."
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

        extension = detect_file_extension(file_path)
        language = identify_programming_language(file_path)
        configuration_format = identify_configuration_format(file_path)
        category = identify_file_category(file_path)

        format_name = (
            language
            or configuration_format
            or (extension.lstrip(".").upper() if extension else Path(file_path).name)
        )

        files.append({
            "path": relative_path,
            "size_bytes": info.get("size_bytes"),
            "modified_at": info.get("modified_at"),
            "extension": extension,
            "format": format_name,
            "category": category,
            "programming_language": language,
            "configuration_format": configuration_format,
            "is_binary": is_binary_file(file_path),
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



@router.get("/project/file/metadata")
def retrieve_project_file_metadata(
    path: str = Query(..., min_length=1)
):
    """Return metadata for one project file without reading its contents."""

    project = get_active_project()

    if project is None:
        raise HTTPException(status_code=404, detail="No active project.")

    allowed, resolved_path, message = select_active_project_file(path)

    if not allowed:
        status_code = (
            403 if "not permitted" in message or "outside" in message
            else 404
        )
        raise HTTPException(status_code=status_code, detail=message)

    if is_secret_file(resolved_path):
        raise HTTPException(
            status_code=403,
            detail="File excluded because it may contain secrets."
        )

    metadata = capture_single_file_metadata(resolved_path, path)

    if metadata["error"]:
        error_message = metadata["error"]

        if isinstance(error_message, str) and "denied" in error_message.lower():
            status_code = 403
        elif not resolved_path.exists():
            status_code = 404
        else:
            status_code = 422

        raise HTTPException(status_code=status_code, detail=error_message)

    extension = detect_file_extension(resolved_path)
    language = identify_programming_language(resolved_path)
    configuration_format = identify_configuration_format(resolved_path)
    category = identify_file_category(resolved_path)

    format_name = (
        language
        or configuration_format
        or (extension.lstrip(".").upper() if extension else resolved_path.name)
    )

    return success_response(
        {
            "project_id": project["project_id"],
            "path": path,
            "name": resolved_path.name,
            "size_bytes": metadata["size_bytes"],
            "modified_at": metadata["modified_at"],
            "extension": extension,
            "format": format_name,
            "category": category,
            "programming_language": language,
            "configuration_format": configuration_format,
            "is_binary": is_binary_file(resolved_path),
            "readable": is_supported_text_file(resolved_path),
        },
        "Project file metadata retrieved."
    )


@router.get("/project/file")
def retrieve_project_file(path: str = Query(..., min_length=1)):
    """Read one permitted text file so the chatbot can inspect its contents."""

    project = get_active_project()

    if project is None:
        raise HTTPException(status_code=404, detail="No active project.")

    allowed, resolved_path, message = select_active_project_file(path)

    if not allowed:
        status_code = 403 if "not permitted" in message or "outside" in message else 404
        raise HTTPException(status_code=status_code, detail=message)

    permitted, validation_message = validate_readable_file(resolved_path)

    if not permitted:
        if "secret" in validation_message.lower():
            status_code = 403
        elif "unsupported" in validation_message.lower():
            status_code = 415
        else:
            status_code = 404

        raise HTTPException(
            status_code=status_code,
            detail=validation_message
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


@router.get("/project/file/chunk")
def retrieve_project_file_chunk(
    path: str = Query(..., min_length=1),
    start_line: int = Query(1, ge=1),
    max_lines: int = Query(500, ge=1, le=2000)
):
    """Retrieve a bounded section of a permitted project text file."""

    project = get_active_project()

    if project is None:
        raise HTTPException(status_code=404, detail="No active project.")

    allowed, resolved_path, message = select_active_project_file(path)

    if not allowed:
        status_code = (
            403 if "not permitted" in message or "outside" in message
            else 404
        )
        raise HTTPException(status_code=status_code, detail=message)

    permitted, validation_message = validate_readable_file(resolved_path)

    if not permitted:
        if "secret" in validation_message.lower():
            status_code = 403
        elif "unsupported" in validation_message.lower():
            status_code = 415
        else:
            status_code = 404

        raise HTTPException(
            status_code=status_code,
            detail=validation_message
        )

    result = read_text_file_chunk(
        resolved_path,
        start_line=start_line,
        max_lines=max_lines
    )

    if not result["success"]:
        error_message = result["error"] or "File chunk could not be read."

        if "secret" in error_message.lower():
            status_code = 403
        elif "unsupported" in error_message.lower():
            status_code = 415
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
            "start_line": result["start_line"],
            "end_line": result["end_line"],
            "has_more": result["has_more"],
            "content": result["content"]
        },
        "Project file chunk retrieved."
    )


@router.get("/project/overview")
def retrieve_project_overview():
    """Return a concise, safe overview of the active project."""

    project = get_active_project()

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="No active project."
        )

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

    directory_count = 0
    file_count = 0
    readable_file_count = 0
    unreadable_file_count = 0

    def inspect_node(node):
        nonlocal directory_count
        nonlocal file_count
        nonlocal readable_file_count
        nonlocal unreadable_file_count

        for child in node.get("children", []):
            if child["type"] == "directory":
                directory_count += 1
                inspect_node(child)
            elif child["type"] == "file":
                file_count += 1
                if child.get("readable", False):
                    readable_file_count += 1
                else:
                    unreadable_file_count += 1

    inspect_node(hierarchy)

    top_level_items = [
        {
            "name": child["name"],
            "type": child["type"],
            "path": child["path"],
            **(
                {"readable": child["readable"]}
                if child["type"] == "file"
                else {}
            ),
        }
        for child in hierarchy["children"]
    ]

    return success_response(
        {
            "project": {
                "project_id": project["project_id"],
                "project_name": project.get("project_name") or root.name,
                "status": project.get("status"),
                "loaded_at": project.get("loaded_at"),
                "last_scanned": project.get("last_scanned"),
                "exists": root.is_dir(),
            },
            "structure": {
                "directory_count": directory_count,
                "file_count": file_count,
                "readable_file_count": readable_file_count,
                "unreadable_file_count": unreadable_file_count,
                "top_level_item_count": len(top_level_items),
                "top_level_items": top_level_items,
            },
        },
        "Project overview retrieved."
    )


@router.get("/project/classification")
def retrieve_project_classification():
    """Classify every permitted file in the active project."""

    project = get_active_project()

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="No active project."
        )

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

    files = []
    category_counts = {
        category: 0 for category in FILE_CATEGORIES
    }
    language_counts = {}

    for relative_path in discover_files(root):
        file_path = root / relative_path

        # Keep the same credential and private-material exclusions
        # used by the existing project file endpoints.
        if is_secret_file(file_path):
            continue

        category = identify_file_category(relative_path)
        language = identify_programming_language(relative_path)
        configuration_format = identify_configuration_format(
            relative_path
        )
        binary = is_binary_file(file_path)

        category_counts[category] += 1

        if language:
            language_counts[language] = (
                language_counts.get(language, 0) + 1
            )

        files.append({
            "path": relative_path,
            "category": category,
            "language": language,
            "configuration_format": configuration_format,
            "binary": binary,
        })

    files.sort(key=lambda item: item["path"].casefold())

    return success_response(
        {
            "project_id": project["project_id"],
            "count": len(files),
            "category_counts": category_counts,
            "language_counts": language_counts,
            "files": files,
        },
        "Project files classified."
    )
