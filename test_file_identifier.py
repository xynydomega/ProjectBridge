from pathlib import Path
import tempfile

from bridge.file_identifier import (
    detect_file_extension,
    identify_programming_language,
    identify_configuration_format,
    identify_file_category,
    is_binary_file,
)


def run_tests():
    tests = []

    def check(name, condition):
        tests.append(condition)
        print(("PASS" if condition else "FAIL"), name)

    # Extension detection
    check(
        "Python extension",
        detect_file_extension("main.py") == ".py"
    )
    check(
        "Uppercase extension",
        detect_file_extension("PHOTO.PNG") == ".png"
    )
    check(
        "File without extension",
        detect_file_extension("README") == ""
    )

    # Programming languages
    check(
        "Python language",
        identify_programming_language("main.py") == "Python"
    )
    check(
        "JavaScript language",
        identify_programming_language("app.js") == "JavaScript"
    )
    check(
        "TypeScript language",
        identify_programming_language("app.ts") == "TypeScript"
    )

    # Configuration formats
    check(
        "JSON configuration",
        identify_configuration_format("settings.json") == "JSON"
    )
    check(
        "TOML configuration",
        identify_configuration_format("pyproject.toml") == "TOML"
    )
    check(
        "YAML configuration",
        identify_configuration_format("config.yaml") == "YAML"
    )

    # File categories
    categories = {
        "main.py": "source_code",
        "index.html": "markup",
        "style.css": "stylesheet",
        "settings.json": "configuration",
        "README.md": "documentation",
        "records.csv": "data",
        "run.ps1": "script",
        "photo.png": "media",
        "backup.zip": "archive",
        "program.exe": "executable",
        "unknown.xyz": "unknown",
    }

    for filename, expected in categories.items():
        check(
            f"Category: {filename}",
            identify_file_category(filename) == expected
        )

    # Binary detection using real temporary files
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)

        text_file = directory / "sample.txt"
        binary_file = directory / "sample.bin"
        empty_file = directory / "empty.txt"

        text_file.write_text("Project Bridge test", encoding="utf-8")
        binary_file.write_bytes(bytes([0, 1, 2, 3, 255]))
        empty_file.write_bytes(b"")

        check("Text file detection", is_binary_file(text_file) is False)
        check("Binary file detection", is_binary_file(binary_file) is True)
        check("Empty file detection", is_binary_file(empty_file) is False)

    print()
    print("TESTS PASSED:", sum(tests), "/", len(tests))
    print("FINAL RESULT:", "PASSED" if all(tests) else "FAILED")


if __name__ == "__main__":
    run_tests()
