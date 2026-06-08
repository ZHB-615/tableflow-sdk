import json
import subprocess
import sys


def run_cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "tableflow_sdk.cli", *args],
        cwd=cwd,
        text=True,
        capture_output=True,
    )


def test_cli_inspect_convert_and_select(tmp_path):
    source = tmp_path / "data.csv"
    source.write_text("name,amount,status\nAlpha,10,open\nBeta,20,closed\n", encoding="utf-8")

    inspect = run_cli("inspect", str(source))
    assert inspect.returncode == 0
    assert "rows: 2" in inspect.stdout
    assert "amount: number" in inspect.stdout

    converted = tmp_path / "data.json"
    convert = run_cli("convert", str(source), str(converted))
    assert convert.returncode == 0
    assert json.loads(converted.read_text(encoding="utf-8"))[0]["name"] == "Alpha"

    selected = tmp_path / "selected.csv"
    select = run_cli("select", str(source), "--columns", "name,amount", "--out", str(selected))
    assert select.returncode == 0
    assert selected.read_text(encoding="utf-8").splitlines()[0] == "name,amount"


def test_cli_bad_args_returns_readable_error(tmp_path):
    result = run_cli("select", str(tmp_path / "missing.csv"), "--columns", "name")
    assert result.returncode != 0
    assert "error:" in result.stderr.lower()
