import pathlib
import re


def test_repository_does_not_contain_private_markers():
    root = pathlib.Path(__file__).resolve().parents[1]
    forbidden = [
        r"C:\\Users\\lenovo",
        r"\.hermes",
        r"sk-[A-Za-z0-9_-]+",
        r"FEISHU_APP_SECRET=.+(?:cli_|[A-Za-z0-9]{12,})",
        r"tenant-token",
    ]
    allowed_files = {"tests/test_security.py", "tests/test_feishu.py"}
    for path in root.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(root).as_posix()
        if rel in allowed_files or rel.endswith(".pyc"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in forbidden:
            assert not re.search(pattern, text), f"{rel} contains forbidden marker {pattern}"
