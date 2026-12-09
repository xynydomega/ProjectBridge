"""
Project Bridge - File Identifier

Defines supported file categories, detects file extensions,
and identifies programming languages.
"""

from pathlib import Path


FILE_CATEGORIES = {
    "source_code": "Programming language source files.",
    "markup": "Document and markup files.",
    "stylesheet": "Visual styling files.",
    "configuration": "Application and project configuration files.",
    "documentation": "Human-readable documentation files.",
    "data": "Structured data and database files.",
    "script": "Shell and command automation files.",
    "media": "Image, audio, and video files.",
    "archive": "Compressed and packaged files.",
    "executable": "Executable programs and libraries.",
    "binary": "Binary files that do not fit another category.",
    "unknown": "Files whose formats cannot be identified."
}

SUPPORTED_CATEGORIES = tuple(FILE_CATEGORIES.keys())


def detect_file_extension(file_path):
    """Return the lowercase extension of a file."""
    return Path(file_path).suffix.lower()


PROGRAMMING_LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".c": "C",
    ".h": "C/C++ Header",
    ".cpp": "C++",
    ".hpp": "C++",
    ".cc": "C++",
    ".cs": "C#",
    ".php": "PHP",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".dart": "Dart",
    ".scala": "Scala",
    ".r": "R",
    ".m": "Objective-C / MATLAB (ambiguous)",
    ".pl": "Perl",
    ".lua": "Lua",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".erl": "Erlang",
    ".hs": "Haskell",
    ".sql": "SQL"
}


def identify_programming_language(file_path):
    """
    Identify a programming language from a file extension.

    Returns None when the extension is not in the language registry.
    """
    extension = detect_file_extension(file_path)
    return PROGRAMMING_LANGUAGES.get(extension)



CONFIGURATION_FORMATS = {
    ".json": "JSON",
    ".jsonc": "JSONC",
    ".json5": "JSON5",
    ".toml": "TOML",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".ini": "INI",
    ".cfg": "CFG",
    ".conf": "CONF",
    ".properties": "Properties",
    ".plist": "Property List"
}


def identify_configuration_format(file_path):
    """
    Identify a configuration format from its extension.

    Returns None if the extension is not recognized.
    """
    extension = detect_file_extension(file_path)
    return CONFIGURATION_FORMATS.get(extension)

FILE_EXTENSION_CATEGORIES = {
    # Programming languages
    **{extension: "source_code" for extension in PROGRAMMING_LANGUAGES},

    # Configuration
    **{extension: "configuration" for extension in CONFIGURATION_FORMATS},

    # Markup
    ".html": "markup",
    ".htm": "markup",
    ".xml": "markup",
    ".svg": "markup",

    # Stylesheets
    ".css": "stylesheet",
    ".scss": "stylesheet",
    ".sass": "stylesheet",
    ".less": "stylesheet",

    # Documentation
    ".md": "documentation",
    ".markdown": "documentation",
    ".txt": "documentation",
    ".rst": "documentation",

    # Data
    ".csv": "data",
    ".tsv": "data",
    ".jsonl": "data",
    ".db": "data",
    ".sqlite": "data",

    # Scripts
    ".ps1": "script",
    ".bat": "script",
    ".cmd": "script",
    ".sh": "script",

    # Media
    ".png": "media",
    ".jpg": "media",
    ".jpeg": "media",
    ".gif": "media",
    ".webp": "media",
    ".mp3": "media",
    ".wav": "media",
    ".mp4": "media",
    ".mov": "media",

    # Archives
    ".zip": "archive",
    ".tar": "archive",
    ".gz": "archive",
    ".7z": "archive",

    # Executables
    ".exe": "executable",
    ".dll": "executable",
    ".msi": "executable"
}


SPECIAL_FILENAMES = {
    "dockerfile": "configuration",
    "makefile": "configuration",
    "procfile": "configuration",
    ".gitignore": "configuration",
    ".gitattributes": "configuration",
    ".editorconfig": "configuration",
    ".env": "configuration",
    "license": "documentation",
    "readme": "documentation",
    "changelog": "documentation"
}
def identify_file_category(file_path):
    """
    Identify a file category using its filename or extension.
    """

    filename = Path(file_path).name.lower()

    if filename in SPECIAL_FILENAMES:
        return SPECIAL_FILENAMES[filename]

    extension = detect_file_extension(file_path)

    return FILE_EXTENSION_CATEGORIES.get(
        extension,
        "unknown"
    )


def is_binary_file(file_path, sample_size=8192):
    """
    Determine whether a file appears to contain binary data.

    Reads a small sample without modifying the file.
    Recognizes common Unicode text encodings.
    Returns True for binary, False for text, or None on access failure.
    """
    try:
        with open(file_path, "rb") as file:
            sample = file.read(sample_size)

        if not sample:
            return False

        binary_signatures = (
            b"\x89PNG\r\n\x1a\n",
            b"\xff\xd8\xff",
            b"GIF87a",
            b"GIF89a",
            b"RIFF",
            b"%PDF-",
            b"PK\x03\x04",
            b"\x1f\x8b",
            b"MZ",
            b"\x7fELF",
        )

        if any(sample.startswith(signature) for signature in binary_signatures):
            return True

        if b"\x00" in sample:
            if sample.startswith((
                b"\xff\xfe",
                b"\xfe\xff",
                b"\xff\xfe\x00\x00",
                b"\x00\x00\xfe\xff"
            )):
                return False

            return True

        for encoding in ("utf-8", "utf-16", "utf-32", "cp1252"):
            try:
                sample.decode(encoding)
                return False
            except UnicodeDecodeError:
                continue

        return True

    except OSError:
        return None

