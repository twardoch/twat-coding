# this_file: src/twat_coding/pystubnik/cli.py
"""Command line interface for pystubnik."""

from pathlib import Path

from rich.console import Console

from twat_coding.pystubnik import _write_stubs
from twat_coding.pystubnik.config import StubConfig
from twat_coding.pystubnik.processors.stub_generation import StubGenerator


class PystubnikCLI:
    """Generate Python stubs for a file or directory."""

    def __init__(self) -> None:
        self.console = Console()

    def generate(
        self,
        input_path: str,
        output_path: str | None = None,
        *,
        overwrite: bool = False,
        include_private: bool = False,
        sort_imports: bool = True,
    ) -> None:
        """Generate a stub beside the source unless output_path is set."""
        source = Path(input_path)
        target = Path(output_path) if output_path is not None else source.with_suffix(".pyi")
        config = StubConfig(input_path=source.parent, include_private=include_private, sort_imports=sort_imports)
        with self.console.status(f"Generating stub for {source}..."):
            _write_stubs({source: target}, StubGenerator(config).generate_stub, overwrite=overwrite)
        self.console.print(f"Successfully generated stub at {target}", style="green", markup=False)

    def generate_dir(
        self,
        input_dir: str,
        output_dir: str | None = None,
        *,
        overwrite: bool = False,
        include_private: bool = False,
        sort_imports: bool = True,
    ) -> None:
        """Mirror Python files under output_dir (defaults to input_dir/stubs)."""
        root = Path(input_dir)
        if not root.is_dir():
            raise NotADirectoryError(input_dir)
        out = Path(output_dir) if output_dir is not None else root / "stubs"
        outputs = {
            p: out / p.relative_to(root).with_suffix(".pyi") for p in sorted(root.rglob("*.py")) if not p.is_dir()
        }
        if not outputs:
            self.console.print("[yellow]No Python files found in directory[/yellow]")
            return

        config = StubConfig(input_path=root, include_private=include_private, sort_imports=sort_imports)
        with self.console.status(f"Generating stubs for {len(outputs)} files..."):
            _write_stubs(outputs, StubGenerator(config).generate_stub, overwrite=overwrite)
        self.console.print(f"Successfully generated stubs in {out}", style="green", markup=False)
