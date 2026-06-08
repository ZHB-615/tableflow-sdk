import importlib.util
import inspect
import pathlib
import sys
import tempfile
import traceback

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class MonkeyPatch:
    def __init__(self):
        self._env = {}

    def setenv(self, key, value):
        import os

        if key not in self._env:
            self._env[key] = os.environ.get(key)
        os.environ[key] = value

    def undo(self):
        import os

        for key, old in self._env.items():
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def run_test(fn):
    kwargs = {}
    cleanup = []
    params = inspect.signature(fn).parameters
    if "tmp_path" in params:
        tmp = tempfile.TemporaryDirectory()
        cleanup.append(tmp.cleanup)
        kwargs["tmp_path"] = pathlib.Path(tmp.name)
    if "monkeypatch" in params:
        mp = MonkeyPatch()
        cleanup.append(mp.undo)
        kwargs["monkeypatch"] = mp
    try:
        fn(**kwargs)
    finally:
        for clean in reversed(cleanup):
            clean()


def main():
    root = pathlib.Path(__file__).resolve().parent
    failures = []
    count = 0
    for path in sorted(root.glob("test_*.py")):
        module = load_module(path)
        for name, fn in inspect.getmembers(module, inspect.isfunction):
            if not name.startswith("test_"):
                continue
            count += 1
            try:
                run_test(fn)
                print(f"PASS {path.name}::{name}")
            except Exception:
                failures.append((path.name, name, traceback.format_exc()))
                print(f"FAIL {path.name}::{name}")
    if failures:
        for filename, name, trace in failures:
            print(f"\n--- {filename}::{name} ---\n{trace}")
        raise SystemExit(1)
    print(f"{count} tests passed")


if __name__ == "__main__":
    main()
