# this_file: tests/test_outputs.py
"""The stub writer never overwrites its input."""

import sys
from pathlib import Path

import pytest

from twat_coding.__main__ import main


def test_generate_when_output_links_to_input_then_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "a.py"
    source.write_text("x = 1\n")
    link = tmp_path / "a.pyi"
    link.symlink_to(source)
    monkeypatch.setattr(sys, "argv", ["twat-coding", "pystubnik", "generate", str(source)])
    with pytest.raises(SystemExit, match="input file"):
        main()
    assert source.read_text() == "x = 1\n"
