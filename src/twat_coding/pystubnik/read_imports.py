#!/usr/bin/env python3
# this_file: src/twat_coding/pystubnik/read_imports.py
"""Extract imports from Python files."""

import ast
from pathlib import Path

from twat.common.cli import run_cli


def ast_to_source(node: ast.Import | ast.ImportFrom) -> str:
    """Convert an AST import node to source code.

    Args:
        node: The AST import node

    Returns:
        The source code representation of the import

    """
    if isinstance(node, ast.Import):
        names = [alias.name for alias in node.names]
        return f"import {', '.join(names)}"
    if isinstance(node, ast.ImportFrom):
        names = [alias.name for alias in node.names]
        module = node.module or ""
        level = "." * node.level
        return f"from {level}{module} import {', '.join(names)}"
    msg = f"Unexpected node type: {type(node)}"
    raise ValueError(msg)


def extract_imports(source: str | bytes) -> list[ast.Import | ast.ImportFrom]:
    """Extract import statements from Python source code.

    Args:
        source: Python source code. Bytes are decoded by their coding declaration, or as UTF-8.

    Returns:
        List of import nodes

    """
    tree = ast.parse(source)
    imports: list[ast.Import | ast.ImportFrom] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            imports.append(node)

    return imports


def process_py_file(file_path: str | Path) -> None:
    """Process a Python file to extract imports.

    Args:
        file_path: Path to the Python file

    """
    file_path = Path(file_path)
    try:
        for node in extract_imports(file_path.read_bytes()):
            print(ast_to_source(node))
    except (SyntaxError, UnicodeError) as exc:
        msg = f"{file_path}: {exc}"
        raise ValueError(msg) from exc


def main() -> None:
    """Main entry point."""
    run_cli(process_py_file, name="twat-coding-imports")


if __name__ == "__main__":
    main()
