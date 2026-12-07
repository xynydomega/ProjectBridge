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

Milestone 1: Project Foundation — Complete

Milestone 2: Project Scanner — In Progress

## Development Status

The project foundation is established. The Project Loader and Directory Scanner are complete. The File Identifier has been implemented and tested; final cleanup remains.

---

# Milestone 2: Project Scanner

## Component 2.1: Project Loader

The project registry is stored locally in `config/projects.json`.

Each registered project contains:

| Field | Type | Purpose |
|---|---|---|
| project_id | String (UUID) | Unique project identifier |
| project_name | String | Project display name |
| project_root | String | Absolute local project directory |
| status | String | loaded or unloaded |
| loaded_at | String (ISO 8601) | Loading timestamp |
| last_scanned | String or null | Most recent scan time |

The registry uses a `projects` array.

An empty registry:

    {
        "projects": []
    }

Security: Project root paths are local configuration and must never be exposed publicly.

General application settings remain in `config/settings.json`.

### Component 2.1 Task Tracker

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

**Verification:** All nine tasks passed functional checks.

**Limitation:** Unloading changes the registry status without deleting original project files. Reloading an already registered, unloaded project through registration is not yet supported.

---

## Component 2.2: Directory Scanner

### Scanning Rules

- Scans the selected project's root directory recursively.
- Discovers folders and files.
- Records relative paths rather than absolute paths.
- Captures file size and UTC modification time.
- Does not read or modify file contents.
- Excludes configured generated and environment directories.
- Excludes `.pyc`, `.pyo`, and `.log` files.
- Skips symbolic links.
- Continues scanning when individual files cannot be accessed.

### Excluded Directories

- `.venv`
- `venv`
- `env`
- `__pycache__`
- `.git`
- `node_modules`
- `.idea`
- `.vscode`
- `dist`
- `build`
- `.pytest_cache`
- `.mypy_cache`

### Component 2.2 Task Tracker

| ID | Task | Status |
|---|---|---|
| 2.2.1 | Define scanning rules | Complete |
| 2.2.2 | Define exclusion rules | Complete |
| 2.2.3 | Implement directory traversal | Complete |
| 2.2.4 | Discover files | Complete |
| 2.2.5 | Capture file metadata | Complete |
| 2.2.6 | Handle inaccessible files | Complete |
| 2.2.7 | Handle symbolic links | Complete |
| 2.2.8 | Test directory scanning | Complete |

**Verification:**
- 3 directories discovered.
- 14 files discovered.
- 14 metadata records generated.
- Exclusion checks passed.
- Relative path checks passed.
- Metadata checks passed.
- Inaccessible-file handling tested.
- Symbolic-link filtering logic tested.

**Result:** All eight tasks passed their functional checks.

---

## Component 2.3: File Identifier

### Purpose

The File Identifier classifies discovered project files so Project Bridge can recognize their formats and determine how they should be handled.

### Supported Categories

| Category | Description |
|---|---|
| source_code | Programming language source files |
| markup | HTML, XML, and related markup |
| stylesheet | CSS and stylesheet formats |
| configuration | Application and project configuration |
| documentation | Human-readable documentation |
| data | Structured data and database files |
| script | Shell and command automation |
| media | Image, audio, and video files |
| archive | Compressed and packaged files |
| executable | Executable programs and libraries |
| binary | Binary files |
| unknown | Unsupported or unrecognized formats |

### Implemented Capabilities

- Detect lowercase file extensions.
- Identify programming languages from extensions.
- Recognize configuration formats including JSON, TOML, YAML, and INI.
- Classify files using an extension-to-category registry.
- Detect likely binary files by inspecting a small sample.
- Handle empty files and common text encodings.
- Return an unknown classification for unsupported extensions.
- Report file access errors during binary detection.

The binary detector is heuristic-based. It does not guarantee perfect identification of every possible file format.

### Component 2.3 Task Tracker

| ID | Task | Status |
|---|---|---|
| 2.3.1 | Define file classification system | Implemented and tested |
| 2.3.2 | Detect file extensions | Implemented and tested |
| 2.3.3 | Identify programming languages | Implemented and tested |
| 2.3.4 | Identify configuration files | Implemented and tested |
| 2.3.5 | Identify binary files | Implemented and tested |
| 2.3.6 | Identify unknown formats | Implemented and tested |
| 2.3.7 | Test file identification | Implemented and tested |

**Final verification:**
- File identifier tests: 23/23 passed.
- Directory Scanner integration test: passed.
- Final code cleanup and verification: complete.
**Security consideration:** Classification does not determine whether a file is safe to publish. Before synchronization, Project Bridge must apply a separate publishing policy to protect local settings, project registries, credentials, private keys, databases, and other sensitive files.

---

## Git Checkpoints

| Milestone | Commit |
|---|---|
| Project foundation | `309b89f` |
| Project configuration and validation | `53a0cfa` |
| Local project registry protection | `b5ee085` |
| Project Loader | `fbed031` |
| Directory Scanner | `6c60249` |

**Note:** The local project registry was removed from current Git tracking, but an earlier version remains in Git history. Removing it from history would require rewriting repository history.



---

## Component 2.4: File Reader

### Purpose

The File Reader reads permitted source and text files from a loaded project without modifying the original files.

### Implemented Capabilities

- Supports programming-language source files, markup, stylesheets, configuration, documentation, structured text data, and scripts.
- Recognizes special text filenames such as `Dockerfile`, `Makefile`, `.gitignore`, and `README`.
- Rejects unsupported formats, including images, archives, and executables.
- Enforces a maximum file size of 1 MiB.
- Supports UTF-8, UTF-8 BOM, UTF-16, UTF-32, and Windows-1252 decoding.
- Reports missing files, permission errors, unsupported encodings, and other file-access errors without crashing.
- Blocks common secret filenames and sensitive directories.
- Reads files without changing their contents or modification timestamps.

### Security Limitations

Secret protection currently uses filename patterns and directory exclusions. It does not guarantee detection of credentials embedded inside otherwise permitted files.

A separate publishing-security policy must be applied before files are exposed publicly. Project Bridge's local settings and project registry must also remain private.

### Component 2.4 Task Tracker

| ID | Task | Status |
|---|---|---|
| 2.4.1 | Define readable file types | Complete |
| 2.4.2 | Define file-size limits | Complete |
| 2.4.3 | Implement text-file reader | Complete |
| 2.4.4 | Handle character encoding | Complete |
| 2.4.5 | Handle unreadable files | Complete |
| 2.4.6 | Implement secret exclusions | Complete |
| 2.4.7 | Implement read-only protection | Complete |
| 2.4.8 | Test file reading | Complete |

### Verification

- Supported file-type checks: 16/16 passed.
- Encoding tests: 4/4 passed.
- Unreadable-file tests: 3/3 passed.
- Secret-exclusion tests: 12/12 passed.
- Read-only tests: 4/4 passed.
- Final integrated file-reading tests: 7/7 passed.
- Exact content comparison against original stored bytes: passed.
- 1 MiB boundary accepted; files above the limit rejected.
- Original files remained unchanged.

**Result:** Component 2.4 implementation and functional tests complete.

---

