from bridge.scanner import capture_file_metadata
from bridge.file_identifier import (
    identify_file_category,
    identify_programming_language,
    is_binary_file
)

metadata = capture_file_metadata(".")

print("PROJECT FILE IDENTIFICATION")
print("-" * 55)

for item in metadata:
    path = item["path"]

    category = identify_file_category(path)
    language = identify_programming_language(path)

    print(f"{path} | {category} | {language}")

print("-" * 55)

checks = {
    ".gitignore": "configuration",
    "README.md": "documentation",
    "bridge/main.py": "source_code",
    "templates/index.html": "markup",
}

passed = True

for path, expected in checks.items():
    actual = identify_file_category(path)
    result = actual == expected
    print(("PASS" if result else "FAIL"), path, actual)
    passed = passed and result

print()
print("INTEGRATION TEST:", "PASSED" if passed else "FAILED")
