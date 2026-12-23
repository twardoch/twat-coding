# this_file: tests/test_integration.py
"""Integration tests for the complete workflow."""

import ast
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.fixture
def sample_project(tmp_path):
    """Create a sample Python project for testing."""
    project_dir = tmp_path / "sample_project"
    project_dir.mkdir()

    # Create main module
    main_py = project_dir / "main.py"
    main_py.write_text("""
from typing import List, Dict, Optional
from pathlib import Path

def process_files(files: List[Path], config: Optional[Dict[str, str]] = None) -> bool:
    \"\"\"Process a list of files with optional configuration.

    Args:
        files: List of file paths to process
        config: Optional configuration dictionary

    Returns:
        True if processing succeeded, False otherwise
    \"\"\"
    if not files:
        return False

    for file in files:
        if not file.exists():
            return False

    return True

class FileProcessor:
    \"\"\"A class for processing files.\"\"\"

    def __init__(self, base_path: Path):
        \"\"\"Initialize with base path.\"\"\"
        self.base_path = base_path

    def process(self, filename: str) -> Optional[str]:
        \"\"\"Process a single file.\"\"\"
        file_path = self.base_path / filename
        if file_path.exists():
            return str(file_path)
        return None

    def _private_method(self) -> None:
        \"\"\"Private method that should be excluded by default.\"\"\"
        pass

# Module level constant
DEFAULT_CONFIG: Dict[str, str] = {"mode": "strict", "verbose": "false"}
""")

    # Create submodule
    submodule_dir = project_dir / "submodule"
    submodule_dir.mkdir()

    init_py = submodule_dir / "__init__.py"
    init_py.write_text("""
\"\"\"Submodule for additional functionality.\"\"\"

from .utils import utility_function

__all__ = ["utility_function"]
""")

    utils_py = submodule_dir / "utils.py"
    utils_py.write_text("""
\"\"\"Utility functions.\"\"\"

def utility_function(x: int, y: int = 10) -> int:
    \"\"\"A utility function.\"\"\"
    return x + y

class UtilityClass:
    \"\"\"A utility class.\"\"\"

    value: int = 42

    def compute(self) -> int:
        \"\"\"Compute a value.\"\"\"
        return self.value * 2
""")

    return project_dir


def test_single_file_stub_generation(sample_project):
    """Test stub generation for a single file."""
    from twat_coding.pystubnik.cli import PystubnikCLI

    cli = PystubnikCLI()
    main_file = sample_project / "main.py"
    stub_file = sample_project / "main.pyi"

    # Generate stub
    cli.generate(input_path=str(main_file), output_path=str(stub_file))

    # Verify stub was created
    assert stub_file.exists()

    # Verify content
    content = stub_file.read_text()

    # Check imports
    assert "from typing import Dict, List, Optional" in content
    assert "from pathlib import Path" in content

    # Check function signature
    assert "def process_files(files: List[Path], config: Optional[Dict[str, str]] = None) -> bool:" in content

    # Check class definition
    assert "class FileProcessor:" in content
    assert "def __init__(self, base_path: Path):" in content
    assert "def process(self, filename: str) -> Optional[str]:" in content

    # Check that private method is excluded by default
    assert "_private_method" not in content

    # Check module constant
    assert "DEFAULT_CONFIG: Dict[str, str]" in content


def test_directory_stub_generation(sample_project):
    """Test stub generation for entire directory."""
    from twat_coding.pystubnik.cli import PystubnikCLI

    cli = PystubnikCLI()
    stub_dir = sample_project / "stubs"

    # Generate stubs for entire project
    cli.generate_dir(input_dir=str(sample_project), output_dir=str(stub_dir))

    # Verify stub files were created
    assert (stub_dir / "main.pyi").exists()
    assert (stub_dir / "submodule" / "__init__.pyi").exists()
    assert (stub_dir / "submodule" / "utils.pyi").exists()

    # Check main.pyi content
    main_content = (stub_dir / "main.pyi").read_text()
    assert "def process_files" in main_content
    assert "class FileProcessor" in main_content

    # Check submodule content
    init_content = (stub_dir / "submodule" / "__init__.pyi").read_text()
    assert "from .utils import utility_function" in init_content

    utils_content = (stub_dir / "submodule" / "utils.pyi").read_text()
    assert "def utility_function(x: int, y: int = 10) -> int:" in utils_content
    assert "class UtilityClass:" in utils_content


def test_stub_generation_with_private_members(sample_project):
    """Test stub generation including private members."""
    from twat_coding.pystubnik.cli import PystubnikCLI

    cli = PystubnikCLI()
    main_file = sample_project / "main.py"
    stub_file = sample_project / "main_with_private.pyi"

    # Generate stub with private members included
    cli.generate(input_path=str(main_file), output_path=str(stub_file), include_private=True)

    # Verify stub was created
    assert stub_file.exists()

    # Verify private method is included
    content = stub_file.read_text()
    assert "_private_method" in content


def test_stub_generation_with_import_sorting(sample_project):
    """Test stub generation with import sorting."""
    from twat_coding.pystubnik.cli import PystubnikCLI

    cli = PystubnikCLI()
    main_file = sample_project / "main.py"
    stub_file = sample_project / "main_sorted.pyi"

    # Generate stub with sorted imports
    cli.generate(input_path=str(main_file), output_path=str(stub_file), sort_imports=True)

    # Verify stub was created
    assert stub_file.exists()

    # Check that imports are sorted
    content = stub_file.read_text()
    lines = content.split("\n")
    import_lines = [line for line in lines if line.startswith(("import ", "from "))]

    # Should be sorted
    assert import_lines == sorted(import_lines)


def test_end_to_end_workflow(sample_project):
    """Test the complete workflow from Python source to stub."""
    from twat_coding.pystubnik.processors.stub_generation import StubGenerator
    from twat_coding.pystubnik.config import StubConfig

    # Create comprehensive config
    config = StubConfig(
        input_path=sample_project,
        output_path=sample_project / "e2e_stubs",
        include_private=False,
        sort_imports=True,
        add_header=True,
        max_docstring_length=100,
    )

    # Create generator
    generator = StubGenerator(config)

    # Process main file
    main_file = sample_project / "main.py"
    stub_content = generator.generate_stub(main_file)

    # Verify comprehensive processing
    assert "# Generated by" in stub_content  # Header
    assert "def process_files" in stub_content  # Function
    assert "class FileProcessor" in stub_content  # Class
    assert "DEFAULT_CONFIG" in stub_content  # Module constant

    # Verify docstrings are preserved but potentially truncated
    assert "Process a list of files" in stub_content

    # Verify private members are excluded
    assert "_private_method" not in stub_content


def test_command_line_interface_integration(sample_project):
    """Test CLI integration if twat-coding command is available."""
    main_file = sample_project / "main.py"
    stub_file = sample_project / "cli_test.pyi"

    subprocess.run(
        [sys.executable, "-m", "twat_coding", "pystubnik", "generate", str(main_file), f"--output_path={stub_file}"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert "def process_files" in stub_file.read_text()


def test_stub_structure_when_class_given_then_members_nested_once(sample_project):
    """Methods and docstrings stay inside their definitions; locals do not leak."""
    from twat_coding.pystubnik.config import StubConfig
    from twat_coding.pystubnik.processors.stub_generation import StubGenerator

    content = StubGenerator(StubConfig(input_path=sample_project)).generate_stub(sample_project / "main.py")

    tree = ast.parse(content)
    functions = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert functions == ["process_files"], content
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
    assert ast.get_docstring(cls) == "A class for processing files."
    assert "file_path" not in content
    assert "Dict[str, str]" in content


@pytest.mark.parametrize("verb", ["generate", "generate-dir"])
def test_error_handling_integration(tmp_path: Path, verb: str) -> None:
    source = tmp_path / "invalid.py"
    source.write_text("def broken(")
    stub = tmp_path / "invalid.pyi"
    stub.write_text("manual")
    if verb == "generate-dir":
        (tmp_path / "also_bad.py").write_text("def broken(")
        (tmp_path / "ok.py").write_text("x = 1")
        args = [str(tmp_path), f"--output-dir={tmp_path}"]
    else:
        args = [str(source)]
    result = subprocess.run(
        [sys.executable, "-m", "twat_coding", "pystubnik", verb, *args, "--overwrite"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "invalid.py" in result.stderr
    assert "Successfully" not in result.stdout
    assert stub.read_text() == "manual"
    if verb == "generate-dir":
        assert "also_bad.py" in result.stderr
        assert (tmp_path / "ok.pyi").is_file()


def test_complex_type_annotations(tmp_path):
    """Test handling of complex type annotations."""
    complex_file = tmp_path / "complex_types.py"
    complex_file.write_text("""
from typing import Union, Callable, TypeVar, Generic, Protocol, Literal
from collections.abc import Mapping, Sequence

T = TypeVar('T')
U = TypeVar('U', bound=str)

class GenericClass(Generic[T, U]):
    def method(self, value: T) -> U:
        pass

def complex_function(
    callback: Callable[[int, str], bool],
    data: Union[Mapping[str, int], Sequence[float]],
    literal_param: Literal['option1', 'option2'] = 'option1'
) -> Union[T, None]:
    pass

class ProtocolExample(Protocol):
    def required_method(self) -> str: ...
""")

    from twat_coding.pystubnik.cli import PystubnikCLI

    cli = PystubnikCLI()
    stub_file = tmp_path / "complex_types.pyi"

    cli.generate(input_path=str(complex_file), output_path=str(stub_file))

    # Verify stub was created
    assert stub_file.exists()

    # Check that complex types are preserved
    content = stub_file.read_text()
    assert "Generic[T, U]" in content
    assert "Callable[[int, str], bool]" in content
    assert "Union[" in content
    assert "Literal[" in content


def test_stub_when_async_function_then_body_does_not_leak(tmp_path):
    """Nothing from inside an async function appears as a module member."""
    from twat_coding.pystubnik.config import StubConfig
    from twat_coding.pystubnik.processors.stub_generation import StubGenerator

    source = tmp_path / "a.py"
    source.write_text("async def f():\n    x = 1\n    def inner():\n        pass\n")

    content = StubGenerator(StubConfig(input_path=tmp_path)).generate_stub(source)

    assert "x" not in [n.target.id for n in ast.parse(content).body if isinstance(n, ast.AnnAssign)], content
    assert "inner" not in content
