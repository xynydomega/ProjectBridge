# Project Bridge - Project Index Format

Schema version: 1

## Purpose

The project index stores the discovered structure and metadata
of a registered project in one structured JSON record.

## Top-level structure

- schema_version: Integer identifying the index format.
- indexed_at: UTC timestamp of the latest index generation.
- project: Project identity and local metadata.
- directories: Array of discovered relative directory paths.
- files: Array of discovered file records.

## Project metadata

- project_id: Existing UUID from the Project Loader.
- project_name: Registered project name.
- project_root: Absolute local project directory.
  PRIVATE: Must never be exposed in the public mirror.

## Directory records

Each directory is represented by its relative path from
the project root.

## File records

Each file record contains:

- path: Relative file path.
- category: Classification from the File Identifier.
- language: Detected programming language, or null.
- configuration_format: Detected configuration format, or null.
- size_bytes: File size in bytes, or null if unavailable.
- modified_at: UTC modification timestamp, or null if unavailable.
- error: Metadata collection error, or null.

## Design rules

1. Use JSON as the persistent index format.
2. Use relative paths for directories and files.
3. Reuse the existing project UUID.
4. Do not store source file contents in the index.
5. Preserve metadata errors instead of crashing.
6. Keep absolute project paths private.
7. Include schema_version for future compatibility.
8. Do not modify original project files.
