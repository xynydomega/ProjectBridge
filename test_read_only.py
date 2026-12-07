from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256

from bridge.file_reader import read_text_file

with TemporaryDirectory() as temp:
    path = Path(temp) / "sample.py"
    original_content = "print('Project Bridge read-only test')\n"
    path.write_text(original_content, encoding="utf-8")

    original_hash = sha256(path.read_bytes()).hexdigest()
    original_modified = path.stat().st_mtime_ns

    result = read_text_file(path)

    final_hash = sha256(path.read_bytes()).hexdigest()
    final_modified = path.stat().st_mtime_ns

    checks = {
        "File read successfully": result["success"],
        "Content unchanged": final_hash == original_hash,
        "Modification time unchanged": final_modified == original_modified,
        "Original content preserved": path.read_text(encoding="utf-8") == original_content,
    }

    for name, passed in checks.items():
        print(("PASS" if passed else "FAIL"), name)

    print()
    print("READ-ONLY TEST:", sum(checks.values()), "/", len(checks))
    print("FINAL RESULT:", "PASSED" if all(checks.values()) else "FAILED")
