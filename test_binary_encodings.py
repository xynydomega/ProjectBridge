from pathlib import Path
import tempfile
from bridge.file_identifier import is_binary_file

with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)

    tests = {
        "utf16.txt": (b"\xff\xfeH\x00i\x00", False),
        "windows1252.txt": (bytes([99, 97, 102, 233]), False),
        "binary.bin": (bytes([0, 1, 2, 3, 255]), True),
    }

    results = []

    for filename, (content, expected) in tests.items():
        path = folder / filename
        path.write_bytes(content)

        actual = is_binary_file(path)
        passed = actual == expected
        results.append(passed)

        print(
            ("PASS" if passed else "FAIL"),
            filename,
            "| Expected:", expected,
            "| Actual:", actual
        )

    print()
    print("RESULT:", "PASSED" if all(results) else "FAILED")
