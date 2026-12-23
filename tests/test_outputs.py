# this_file: tests/test_outputs.py
"""Exercise the CLI and Python stub writers against real files."""

import sys
from pathlib import Path

import pytest

from twat_coding import main
from twat_coding.__main__ import cmd_pystubnik
from twat_coding.pystubnik import SmartStubGenerator, generate_stub


@pytest.mark.parametrize("option", ["--typo=yes", "--config-file=x", "-o=x", "--overwrite=maybe", "--help"])
def test_generate_validates_before_dispatch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, option: str) -> None:
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "a.py"
    source.write_text("x = 1")
    monkeypatch.setattr(sys, "argv", ["twat-coding-pystubnik", "generate", str(source), option])
    if option == "--help":
        cmd_pystubnik()
    else:
        with pytest.raises(SystemExit) as exc:
            cmd_pystubnik()
        assert exc.value.code == 2
    assert list(tmp_path.iterdir()) == [source]


def test_plugin_numeric_path_and_overwrite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    Path("2024_01").write_text("x = 1")
    target = Path("2024_01.pyi")
    target.write_text("manual")
    args = ["twat.coding", "pystubnik", "generate", "2024_01"]
    for flag in ([], ["--overwrite=false"]):
        monkeypatch.setattr(sys, "argv", args + flag)
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 1
        assert target.read_text() == "manual"
    monkeypatch.setattr(sys, "argv", [*args, "--overwrite"])
    main()
    assert "x: int" in target.read_text()


@pytest.mark.parametrize("command", ["generate", "generate-dir"])
def test_sort_imports_false_preserves_source_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    source = tmp_path / "a.py"
    imports = """from typing import Optional as O
import sys, os
from pathlib import Path as P
from typing import Union as U
import json as js
"""
    source.write_text(imports)
    target = source.with_suffix(".pyi") if command == "generate" else tmp_path / "stubs/a.pyi"
    input_path = source if command == "generate" else tmp_path
    monkeypatch.setattr(
        sys,
        "argv",
        ["twat-coding", "pystubnik", command, str(input_path), "--sort-imports=false"],
    )

    main()

    import_lines = [line for line in target.read_text().splitlines() if line.startswith(("import ", "from "))]
    assert import_lines == imports.splitlines()


@pytest.mark.asyncio
async def test_generate_stub_protects_source_and_existing_files(tmp_path: Path) -> None:
    source = tmp_path / "a.py"
    source.write_text("x = 1")
    target = tmp_path / "a.pyi"
    target.write_text("manual")
    with pytest.raises(FileExistsError):
        await generate_stub(source, target)
    assert target.read_text() == "manual"
    with pytest.raises(ValueError, match="input"):
        await generate_stub(source, source, overwrite=True)
    result = await generate_stub(source, target, overwrite=True)
    assert target.read_text() == result.stub_content


@pytest.mark.parametrize("api", [False, True])
def test_preflight_all_inputs_before_writing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, api: bool) -> None:
    files = [tmp_path / folder / "foo.py" for folder in ("one", "two")]
    for i, source in enumerate(files):
        source.parent.mkdir()
        source.write_text(f"x = {i}")
    out = tmp_path / "stubs"
    first, last = (out / folder / "foo.pyi" for folder in ("one", "two"))
    last.parent.mkdir(parents=True)
    if api:
        last.hardlink_to(files[0])
        generator = SmartStubGenerator(files=files, output_dir=out)
        with pytest.raises(ValueError, match="input"):
            generator.generate(overwrite=True)
    else:
        last.symlink_to(files[0])
        monkeypatch.setattr(sys, "argv", ["twat.coding", "pystubnik", "generate-dir", str(tmp_path), "--overwrite"])
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 1
    assert not first.exists()
    assert files[0].read_text() == "x = 0"
    if api:
        last.unlink()
        generator.generate()
        assert "x = 0" in first.read_text()
        assert "x = 1" in last.read_text()
        with pytest.raises(FileExistsError):
            generator.generate()


def test_generate_when_output_links_to_input_then_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from twat_coding.__main__ import main as script

    source = tmp_path / "a.py"
    source.write_text("x = 1\n")
    link = tmp_path / "a.pyi"
    link.symlink_to(source)
    monkeypatch.setattr(sys, "argv", ["twat-coding", "pystubnik", "generate", str(source), "--overwrite"])
    with pytest.raises(SystemExit) as exc:
        script()
    assert exc.value.code == 1
    assert source.read_text() == "x = 1\n"
    assert link.is_symlink()


def test_batch_normalizes_relative_parents(tmp_path: Path) -> None:
    nested = tmp_path / "nested"
    nested.mkdir()
    first = nested / "a.py"
    second = nested / ".." / "b.py"
    first.write_text("a = 1")
    second.write_text("b = 2")
    out = tmp_path / "out"
    SmartStubGenerator(files=[first, second], output_dir=out).generate()
    assert (out / "nested/a.pyi").is_file()
    assert (out / "b.pyi").is_file()
    assert not (tmp_path / "b.pyi").exists()


def test_batch_preflight_rejects_file_directory_conflict(tmp_path: Path) -> None:
    first = tmp_path / "a.py"
    last = tmp_path / "a.pyi" / "b.py"
    last.parent.mkdir()
    first.write_text("a = 1")
    last.write_text("b = 2")
    out = tmp_path / "out"
    with pytest.raises(ValueError, match=r"a\.pyi"):
        SmartStubGenerator(files=[first, last], output_dir=out).generate(overwrite=True)
    assert not out.exists()


def test_directory_preflight_includes_dangling_input(tmp_path: Path) -> None:
    from twat_coding.pystubnik.cli import PystubnikCLI

    target = tmp_path / "stubs/good.pyi"
    (tmp_path / "good.py").write_text("x = 1")
    (tmp_path / "bad.py").symlink_to(target)
    with pytest.raises(ValueError, match="input"):
        PystubnikCLI().generate_dir(str(tmp_path), overwrite=True)
    assert not target.exists()


def test_directory_preflight_rejects_broken_parent(tmp_path: Path) -> None:
    from twat_coding.pystubnik.cli import PystubnikCLI

    out = tmp_path / "stubs"
    out.mkdir()
    (out / "last").symlink_to(tmp_path / "missing", target_is_directory=True)
    (tmp_path / "first.py").write_text("a = 1")
    (tmp_path / "last").mkdir()
    (tmp_path / "last/b.py").write_text("b = 2")
    with pytest.raises(NotADirectoryError, match="last"):
        PystubnikCLI().generate_dir(str(tmp_path))
    assert not (out / "first.pyi").exists()
