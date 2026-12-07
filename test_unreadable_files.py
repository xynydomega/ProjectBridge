from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bridge.file_reader import read_text_file


def check(name, result, expected_error):
    passed = (
        result["success"] is False
        and result["content"] is None
        and result["encoding"] is None
        and result["error"] == expected_error
    )
    print(("PASS" if passed else "FAIL"), name)
    if not passed:
        print("  RESULT:", result)
    return passed


results = []

# Test 1: Missing file
result = read_text_file("missing_test_file.py")
results.append(check(
    "Missing file",
    result,
    "File does not exist."
))

# Test 2: Permission error (simulated)
with TemporaryDirectory() as temporary:
    path = Path(temporary) / "restricted.py"
    path.write_text("test", encoding="utf-8")

    with patch.object(Path, "read_bytes", side_effect=PermissionError):
        result = read_text_file(path)

    results.append(check(
        "Permission denied",
        result,
        "Permission denied. File cannot be accessed."
    ))

# Test 3: Unsupported encoding
with TemporaryDirectory() as temporary:
    path = Path(temporary) / "invalid.py"
    path.write_bytes(b"\x81")

    result = read_text_file(path)

    results.append(check(
        "Unsupported encoding",
        result,
        "File encoding is not supported."
    ))

print()
print("TESTS PASSED:", sum(results), "/", len(results))
print("FINAL RESULT:", "PASSED" if all(results) else "FAILED")
