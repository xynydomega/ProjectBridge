from pathlib import Path
from tempfile import TemporaryDirectory

from bridge.file_reader import (
    read_text_file,
    MAX_FILE_SIZE_BYTES,
)

passed = 0
failed = 0

def check(name, condition):
    global passed, failed

    if condition:
        passed += 1
        print("PASS", name)
    else:
        failed += 1
        print("FAIL", name)


with TemporaryDirectory() as temp:
    folder = Path(temp)

    # 1. Compare reader output with the actual stored file
    normal = folder / "sample.py"
    normal.write_text("print('Project Bridge')\n", encoding="utf-8")

    original_bytes = normal.read_bytes()
    expected_content = original_bytes.decode("utf-8")
    result = read_text_file(normal)

    check(
        "Read supported source file exactly",
        result["success"] and result["content"] == expected_content
    )

    check(
        "Original file bytes remain unchanged",
        normal.read_bytes() == original_bytes
    )

    # 2. Exact size limit
    boundary = folder / "boundary.py"
    boundary.write_bytes(b"A" * MAX_FILE_SIZE_BYTES)
    result = read_text_file(boundary)

    check(
        "File at 1 MiB limit is accepted",
        result["success"] and len(result["content"]) == MAX_FILE_SIZE_BYTES
    )

    # 3. Oversized file
    large = folder / "large.py"
    large.write_bytes(b"A" * (MAX_FILE_SIZE_BYTES + 1))
    result = read_text_file(large)

    check(
        "File above 1 MiB is rejected",
        not result["success"] and "size limit" in result["error"].lower()
    )

    # 4. Secret file
    secret = folder / ".env"
    secret.write_text("API_KEY=example-secret", encoding="utf-8")
    result = read_text_file(secret)

    check(
        "Secret file is blocked",
        not result["success"] and result["content"] is None
    )

    # 5. Unsupported format
    image = folder / "photo.png"
    image.write_bytes(b"\x89PNG")
    result = read_text_file(image)

    check(
        "Unsupported binary format is rejected",
        not result["success"] and result["content"] is None
    )

    # 6. Missing file
    result = read_text_file(folder / "missing.py")

    check(
        "Missing file returns an error",
        not result["success"] and result["content"] is None
    )


print()
print("TESTS PASSED:", passed)
print("TESTS FAILED:", failed)
print("FINAL RESULT:", "PASSED" if failed == 0 else "FAILED")

if failed:
    raise SystemExit(1)
