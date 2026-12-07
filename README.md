# Project Bridge

A reusable platform for inspecting and synchronizing local software projects.

## Core Components
1. Project Manager
2. Project Scanner
3. Dependency Engine
4. File Watcher
5. Web Interface

## Technology
- Python
- FastAPI
- Uvicorn
- Watchdog

## Current Progress
Milestone 1: Project Foundation

## Development Status
Foundation created. Application startup implementation in progress.

## Milestone 2: Project Scanner

### Component 2.1: Project Loader

#### Project Configuration

The project registry is stored in `config/projects.json`.

Each registered project must contain:

| Field | Type | Purpose |
|---|---|---|
| project_id | String (UUID) | Unique project identifier |
| project_name | String | Project display name |
| project_root | String | Absolute local project directory |
| status | String | loaded or unloaded |
| loaded_at | String (ISO 8601) | Most recent loading time |
| last_scanned | String or null | Most recent scan time |

The registry uses a `projects` array to store project records.

An empty registry is represented by:

    {
        "projects": []
    }

Security: Project root paths are local configuration and must not be exposed publicly.

General application settings remain in `config/settings.json`.

### Component 2.1: Project Loader

| ID | Task | Status |
|---|---|---|
| 2.1.1 | Define project configuration | Complete |
| 2.1.2 | Create project validation function | Complete |
| 2.1.3 | Implement directory selection | Complete |
| 2.1.4 | Create project registration function | Complete |
| 2.1.5 | Generate unique project ID | Complete |
| 2.1.6 | Store loaded project information | Complete |
| 2.1.7 | Implement project unloading | Complete |
| 2.1.8 | Test project loading | Complete |
| 2.1.9 | Test project unloading | Complete |

**Verification:** All nine tasks passed their functional checks.

**Important:** Unloading changes the registry status without deleting the original project files. Unloaded projects currently cannot be reloaded through registration.



**Component 2.2 Verification:**
- All eight tasks completed and tested.
- Directory traversal successfully discovered project folders.
- File discovery supports all file types except explicitly excluded generated files.
- Excluded directories and file extensions were verified.
- File metadata includes relative path, size in bytes, and UTC modification time.
- Inaccessible files are recorded as errors without stopping the scan.
- Symbolic links are excluded from traversal and file discovery.
- Final test: 3 directories, 14 files, and 14 metadata records.
- No project file contents were read or modified by the scanner.
