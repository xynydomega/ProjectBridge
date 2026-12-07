from pathlib import Path
from tempfile import TemporaryDirectory
from bridge.file_reader import read_text_file

text = "Project Bridge encoding test: café"

encodings = {
    "UTF-8": ("utf-8", "UTF-8"),
    "UTF-8 BOM": ("utf-8-sig", "UTF-8 BOM"),
    "UTF-16": ("utf-16", "UTF-16"),
    "Windows-1252": ("cp1252", "Windows-1252"),
}

with TemporaryDirectory() as temp:
    for name, (codec, expected_encoding) in encodings.items():
        path = Path(temp) / "sample.txt"
        path.write_bytes(text.encode(codec))

        result = read_text_file(path)

        passed = (
            result["success"]
            and result["content"] == text
            and result["encoding"] == expected_encoding
        )

        print(
            ("PASS" if passed else "FAIL"),
            name,
            "| detected:", result.get("encoding"),
            "| error:", result["error"]
        )
