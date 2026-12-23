# this_file: src/twat_coding/__init__.py
"""twat-coding: Python toolkit for code analysis and smart stub generation."""

from __future__ import annotations
from .__version__ import __version__


from .pystubnik.config import StubConfig
from .pystubnik.processors.stub_generation import StubGenerator


def main() -> None:
    """Run the command line interface. Called by ``twat coding``."""
    from twat_coding.__main__ import main as cli_main

    cli_main()


__all__ = [
    "StubConfig",
    "StubGenerator",
    "__version__",
    "main",
]
