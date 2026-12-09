"""
Project Bridge - File Reader

Defines which file formats are permitted for text reading.
"""

from pathlib import Path


READABLE_EXTENSIONS = {
    # Programming languages
    ".py", ".js", ".jsx", ".mjs", ".cjs",
    ".ts", ".tsx", ".java", ".c", ".h",
    ".cpp", ".hpp", ".cc", ".cs", ".php",
    ".go", ".rs", ".rb", ".swift", ".kt",
    ".kts", ".dart", ".scala", ".r",
    ".m", ".pl", ".lua", ".ex", ".exs",
    ".erl", ".hs", ".sql",

    # Markup
    ".html", ".htm", ".xml", ".svg",

    # Stylesheets
    ".css", ".scss", ".sass", ".less",

    # Configuration
    ".json", ".jsonc", ".json5", ".toml",
    ".yaml", ".yml", ".ini", ".cfg",
    ".conf", ".properties", ".plist",

    # Documentation
    ".md", ".markdown", ".txt", ".rst",

    # Structured text data
    ".csv", ".tsv", ".jsonl",

    # Scripts
    ".ps1", ".bat", ".cmd", ".sh",
}


READABLE_SPECIAL_FILENAMES = {
    "readme",
    "license",
    "changelog",
    "dockerfile",
    "makefile",
    "procfile",
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
}


def is_supported_text_file(file_path):
    """
    Check whether a file format is supported for text reading.

    This checks file type only. Security exclusions and size
    restrictions will be applied by the reader.
    """

    path = Path(file_path)
    filename = path.name.lower()

    if filename in READABLE_SPECIAL_FILENAMES:
        return True

    return path.suffix.lower() in READABLE_EXTENSIONS

# Maximum permitted file size: 1 MiB.
MAX_FILE_SIZE_BYTES = 1_048_576


def read_text_file(file_path):
    """
    Read a permitted text file without modifying the original.

    Returns a structured result instead of crashing on errors.
    """

    path = Path(file_path)

    if is_secret_file(path):
        return {
            "success": False,
            "content": None,
            "encoding": None,
            "error": "File excluded because it may contain secrets."
        }

    if not is_supported_text_file(path):
        return {
            "success": False,
            "content": None,
            "encoding": None,
            "error": "Unsupported file type."
        }

    try:
        if path.stat().st_size > MAX_FILE_SIZE_BYTES:
            return {
                "success": False,
                "content": None,
                "encoding": None,
                "error": "File exceeds the 1 MiB size limit."
            }

        content, encoding = decode_text_bytes(path.read_bytes())

        return {
            "success": True,
            "content": content,
            "encoding": encoding,
            "error": None
        }

    except FileNotFoundError:
        error_message = "File does not exist."

    except PermissionError:
        error_message = "Permission denied. File cannot be accessed."

    except UnicodeError:
        error_message = "File encoding is not supported."

    except OSError:
        error_message = "An operating-system error prevented file access."

    return {
        "success": False,
        "content": None,
        "encoding": None,
        "error": error_message
    }

def decode_text_bytes(data):
    """
    Decode text using common character encodings.

    BOM checks come first because UTF-32 LE begins with
    the same initial bytes as UTF-16 LE.
    """

    # UTF-32
    if data.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        return data.decode("utf-32"), "UTF-32"

    # UTF-8 with BOM
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig"), "UTF-8 BOM"

    # UTF-16
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16"), "UTF-16"

    # Try ordinary UTF-8 first
    try:
        return data.decode("utf-8"), "UTF-8"
    except UnicodeError:
        pass

    # Fall back to common Windows text encoding
    try:
        return data.decode("cp1252"), "Windows-1252"
    except UnicodeError:
        raise UnicodeError("Unsupported or invalid text encoding.")







# Files and directories that must never be read.
SECRET_DIRECTORIES = {
    ".ssh",
    ".aws",
    ".azure",
    ".kube",
    ".gnupg",
    "secrets",
    "credentials",
    "private_keys",
}

SECRET_FILENAME_PATTERNS = {
    ".env*",
    "*.secret",
    "*.secrets",
    "*credential*",
    "*password*",
    "*passwd*",
    "*api_key*",
    "*apikey*",
    "*access_token*",
    "*refresh_token*",
    "*private_key*",
    "id_rsa*",
    "id_ed25519*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.jks",
    "*.keystore",
}


def is_secret_file(file_path):
    """Return True when a file path matches a secret exclusion."""

    from fnmatch import fnmatch

    path = Path(file_path)

    if any(part.lower() in SECRET_DIRECTORIES for part in path.parts):
        return True

    filename = path.name.lower()

    return any(
        fnmatch(filename, pattern)
        for pattern in SECRET_FILENAME_PATTERNS
    )



def validate_readable_file(file_path):
    """Confirm that a selected file is permitted for text reading."""

    path = Path(file_path)

    if not path.is_file():
        return False, "Requested path is not a file."

    if is_secret_file(path):
        return False, "File access is blocked because it may contain secrets."

    if not is_supported_text_file(path):
        return False, "Unsupported file type. This reader supports text files."

    return True, "File is permitted for reading."


def detect_file_encoding(file_path):
    """Detect a text file's encoding from its BOM or a bounded sample."""

    import codecs

    path = Path(file_path)

    with path.open("rb") as file:
        sample = file.read(65536)

    # UTF-32 must be checked before UTF-16 because their BOMs overlap.
    if sample.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        return "utf-32"

    if sample.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"

    if sample.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"

    decoder = codecs.getincrementaldecoder("utf-8")()

    try:
        decoder.decode(sample, final=False)
        return "utf-8"
    except UnicodeError:
        return "cp1252"

def read_text_file_chunk(file_path, start_line=1, max_lines=500):
    """
    Read a bounded range of lines without loading the entire file.

    Line numbering starts at 1. Original line endings are preserved.
    """

    from itertools import islice

    path = Path(file_path)

    if not path.is_file():
        return {
            "success": False,
            "content": None,
            "encoding": None,
            "start_line": start_line,
            "end_line": None,
            "has_more": False,
            "error": "File does not exist."
        }

    if is_secret_file(path):
        return {
            "success": False,
            "content": None,
            "encoding": None,
            "start_line": start_line,
            "end_line": None,
            "has_more": False,
            "error": "File excluded because it may contain secrets."
        }

    if not is_supported_text_file(path):
        return {
            "success": False,
            "content": None,
            "encoding": None,
            "start_line": start_line,
            "end_line": None,
            "has_more": False,
            "error": "Unsupported file type."
        }

    if (
        not isinstance(start_line, int)
        or isinstance(start_line, bool)
        or start_line < 1
        or not isinstance(max_lines, int)
        or isinstance(max_lines, bool)
        or max_lines < 1
    ):
        return {
            "success": False,
            "content": None,
            "encoding": None,
            "start_line": start_line,
            "end_line": None,
            "has_more": False,
            "error": "Invalid line range."
        }

    try:
        encoding = detect_file_encoding(path)

        with path.open(
            "r",
            encoding=encoding,
            errors="strict",
            newline=""
        ) as file:
            selected = list(islice(file, start_line - 1, start_line - 1 + max_lines + 1))

        has_more = len(selected) > max_lines
        selected = selected[:max_lines]

        return {
            "success": True,
            "content": "".join(selected),
            "encoding": encoding,
            "start_line": start_line,
            "end_line": start_line + len(selected) - 1 if selected else None,
            "has_more": has_more,
            "error": None
        }

    except FileNotFoundError:
        error_message = "File does not exist."
    except PermissionError:
        error_message = "Permission denied. File cannot be accessed."
    except UnicodeError:
        error_message = "File encoding is not supported."
    except OSError:
        error_message = "An operating-system error prevented file access."

    return {
        "success": False,
        "content": None,
        "encoding": None,
        "start_line": start_line,
        "end_line": None,
        "has_more": False,
        "error": error_message
    }
