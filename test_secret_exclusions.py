from pathlib import Path
from tempfile import TemporaryDirectory

from bridge.file_reader import read_text_file

blocked = [
    ".env",
    ".env.local",
    "credentials.json",
    "passwords.txt",
    "api_key.json",
    "id_rsa",
    "certificate.pem",
    "secrets/config.json",
    ".ssh/id_ed25519",
]

allowed = [
    "main.py",
    "package.json",
    "README.md",
]

with TemporaryDirectory() as temporary:
    root = Path(temporary)

    for filename in blocked + allowed:
        path = root / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Project Bridge security test", encoding="utf-8")

    passed = 0
    total = len(blocked) + len(allowed)

    for filename in blocked:
        result = read_text_file(root / filename)
        success = (
            not result["success"]
            and result["error"] == "File excluded because it may contain secrets."
        )
        print(("PASS" if success else "FAIL"), "BLOCK:", filename)
        passed += success

    for filename in allowed:
        result = read_text_file(root / filename)
        success = result["success"]
        print(("PASS" if success else "FAIL"), "ALLOW:", filename)
        passed += success

    print()
    print("SECURITY TESTS:", passed, "/", total)
    print("FINAL RESULT:", "PASSED" if passed == total else "FAILED")
