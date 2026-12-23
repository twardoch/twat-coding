# this_file: src/twat_coding/__main__.py
"""CLI entry point for twat-coding."""

from __future__ import annotations

from twat.common.cli import run_cli

from twat_coding.pystubnik.cli import PystubnikCLI
from twat_coding.pystubnik.read_imports import process_py_file


def _version() -> str:
    """Print the twat-coding package version."""
    from twat_coding.__version__ import __version__

    return __version__


COMMANDS: dict[str, object] = {
    "version": _version,
    "pystubnik": PystubnikCLI,
    "imports": process_py_file,
}


def main() -> None:
    """Main entry point for twat-coding."""
    run_cli(COMMANDS, name="twat-coding")


# Per-leaf / per-group dashed-entry helpers
def cmd_version() -> None:
    """Entry point for twat-coding-version."""
    run_cli(_version, name="twat-coding-version")


def cmd_pystubnik() -> None:
    """Entry point for twat-coding-pystubnik (group)."""
    run_cli(PystubnikCLI, name="twat-coding-pystubnik")


def cmd_imports() -> None:
    """Entry point for twat-coding-imports."""
    run_cli(process_py_file, name="twat-coding-imports")


if __name__ == "__main__":
    main()
