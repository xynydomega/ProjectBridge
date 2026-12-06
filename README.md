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
