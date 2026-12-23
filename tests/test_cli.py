# this_file: tests/test_cli.py
"""Tests for twat-coding CLI entry points."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from twat_coding.__main__ import cmd_imports
from twat_coding.pystubnik.read_imports import process_py_file


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "twat_coding", *args],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "args", [[], ["pystubnik"], ["pystubnik", "generate"], ["pystubnik", "generate-dir"], ["imports"]]
)
def test_help_exits_zero(args: list[str]) -> None:
    result = run([*args, "--help"])
    assert result.returncode == 0
    assert "NAME" in result.stdout


def test_version_leaf():
    """twat-coding version prints a semver string."""
    result = run(["version"])
    assert result.returncode == 0
    version = (result.stdout or result.stderr).strip()
    assert version, "version output must not be empty"
    parts = version.split(".")
    assert len(parts) >= 2, f"Expected semver, got: {version!r}"


def test_imports_script_numeric_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("123").write_text("import os")
    monkeypatch.setattr(sys, "argv", ["twat-coding-imports", "123"])
    cmd_imports()
    assert capsys.readouterr().out.strip() == "import os"


@pytest.mark.parametrize(
    "args",
    [["pystubnik", "generate", "missing.py"], ["pystubnik", "generate-dir", "missing.py"], ["imports", "missing.py"]],
)
def test_missing_input(args: list[str]) -> None:
    result = run(args)
    assert result.returncode == 1
    assert "missing.py" in result.stderr


def test_imports_process(tmp_path: Path):
    """twat-coding imports processes a Python file and prints import lines."""
    py_file = tmp_path / "sample.py"
    py_file.write_text("import os\nfrom pathlib import Path\n")
    result = run(["imports", str(py_file)])
    assert result.returncode == 0
    output = result.stdout
    assert "import os" in output
    assert "from pathlib import Path" in output


@pytest.mark.parametrize(
    "data", [b"# coding: latin-1\nimport caf\xe9\n", b"import caf\xc3\xa9\n", b"\xef\xbb\xbfimport caf\xc3\xa9\n"]
)
def test_imports_decodes_source(tmp_path: Path, data: bytes, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "source.py"
    source.write_bytes(data)
    process_py_file(source)
    assert capsys.readouterr().out == "import caf\u00e9\n"


@pytest.mark.parametrize("data", [b"def broken(", b"\xff"])
def test_imports_reports_invalid_file(tmp_path: Path, data: bytes) -> None:
    source = tmp_path / "bad.py"
    source.write_bytes(data)
    result = run(["imports", str(source)])
    assert result.returncode == 1
    assert "bad.py" in result.stderr
