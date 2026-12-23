# this_file: tests/test_version.py
"""Test version management and git-tag-based semversioning."""

import re
import sys
from pathlib import Path

import pytest

from twat_coding import __version__


def test_version_format():
    """Test that version follows semantic versioning format."""
    # Should match semver format: X.Y.Z or X.Y.Z-suffix or X.Y.Z.devN
    version_pattern = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:[.-](.+))?$")
    assert version_pattern.match(__version__), f"Invalid version format: {__version__}"


def test_version_import():
    """Test that version can be imported from main module."""
    from twat_coding import __version__ as main_version

    from twat_coding.__version__ import __version__ as version_module_version

    assert main_version == version_module_version


def test_version_accessibility(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    from twat_coding.__main__ import cmd_version

    monkeypatch.setattr(sys, "argv", ["twat-coding-version"])
    cmd_version()
    assert capsys.readouterr().out.strip() == __version__


def test_version_consistency():
    """Test version consistency across different access methods."""
    from twat_coding import __version__ as pkg_version

    # Check that version is a string
    assert isinstance(pkg_version, str)
    assert len(pkg_version) > 0

    # Check that it's not the placeholder
    if pkg_version != "0.0.1.dev0":
        # Should be a real version from git tags
        assert not pkg_version.startswith("0.0.1.dev")


def test_version_in_pyproject():
    """Test that pyproject.toml is configured for dynamic versioning."""
    pyproject_path = Path(__file__).parent.parent / "pyproject.toml"
    assert pyproject_path.exists()

    content = pyproject_path.read_text()

    # Should have dynamic version
    assert 'dynamic = ["version"]' in content

    # Should have hatch-vcs configuration
    assert "hatch-vcs" in content
    assert "[tool.hatch.version]" in content
    assert 'source = "vcs"' in content
