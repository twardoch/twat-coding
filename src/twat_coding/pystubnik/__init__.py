# this_file: src/twat_coding/pystubnik/__init__.py
"""Smart stub generation for Python code.

This package provides tools for generating high-quality type stubs for Python code,
with support for multiple backends and intelligent processing of imports,
docstrings, and code importance.
"""

import asyncio
import sys
from collections.abc import Callable, Mapping, Sequence
from importlib.metadata import version
from os.path import abspath, commonpath
from pathlib import Path
from typing import Literal, Protocol

from loguru import logger
from twat.common.files import atomic_output, check_output

from twat_coding.pystubnik.backends import StubBackend
from twat_coding.pystubnik.backends.ast_backend import ASTBackend
from twat_coding.pystubnik.backends.mypy_backend import MypyBackend
from twat_coding.pystubnik.config import StubConfig
from twat_coding.pystubnik.core.config import (
    Backend,
    ImportanceLevel,
    PathConfig,
    ProcessingConfig,
    RuntimeConfig,
    StubGenConfig,
    TruncationConfig,
)
from twat_coding.pystubnik.core.types import (
    ArgInfo,
    ClassInfo,
    FunctionInfo,
    ModuleInfo,
    PathLike,
    StubResult,
)
from twat_coding.pystubnik.core.utils import setup_logging
from twat_coding.pystubnik.errors import (
    ASTError,
    ConfigError,
    ErrorCode,
    MyPyError,
    StubGenerationError,
)
from twat_coding.pystubnik.processors.docstring import DocstringProcessor
from twat_coding.pystubnik.processors.importance import (
    ImportanceConfig,
    ImportanceProcessor,
)
from twat_coding.pystubnik.processors.imports import ImportProcessor


def _write_stubs(
    outputs: dict[Path, Path], render: Callable[[Path], str], *, overwrite: bool, keep_going: bool = True
) -> None:
    """Check the whole batch before publishing any file."""
    seen: set[Path] = set()
    for target in outputs.values():
        check_output(target, outputs, overwrite=overwrite)
        for parent in target.parents:
            if parent.is_symlink() and not parent.is_dir():
                raise NotADirectoryError(str(parent))
        resolved = target.resolve()
        if resolved in seen or target.is_dir():
            msg = f"Conflicting stub destination: {target}"
            raise ValueError(msg)
        seen.add(resolved)
    for target in seen:
        if any(parent in seen for parent in target.parents):
            msg = f"Stub destination requires another stub as a directory: {target}"
            raise ValueError(msg)

    for source in outputs:
        if not source.is_file():
            msg = f"Missing or invalid input file: {source}"
            raise FileNotFoundError(msg)

    failures = []
    for source, target in outputs.items():
        try:
            content = render(source)
            with atomic_output(target, inputs=outputs, overwrite=overwrite) as temp:
                temp.write_text(content, encoding="utf-8")
        except Exception as exc:
            if not keep_going:
                raise
            failures.append(f"{source}: {exc}")
    if failures:
        msg = "Failed to generate stubs: " + "; ".join(failures)
        raise RuntimeError(msg)


def _convert_to_stub_gen_config(config: StubConfig) -> StubGenConfig:
    """Convert StubConfig to StubGenConfig.

    Args:
        config: Source configuration

    Returns:
        Converted configuration

    """
    return StubGenConfig(
        paths=PathConfig(
            output_dir=config.output_path or Path("out"),
            doc_dir=Path(config.doc_dir) if config.doc_dir else None,
            search_paths=[Path(p) for p in config.search_paths],
            modules=list(config.modules),
            packages=list(config.packages),
            files=list(config.files),
        ),
        runtime=RuntimeConfig.create(
            backend=Backend.AST if config.backend == "ast" else Backend.MYPY,
            python_version=config.python_version,
            interpreter=config.interpreter,
            no_import=config.no_import,
            inspect=config.inspect,
            parse_only=config.parse_only,
            ignore_errors=config.ignore_errors,
            verbose=config.verbose,
            quiet=config.quiet,
            parallel=config.parallel,
            max_workers=config.max_workers,
        ),
        processing=ProcessingConfig(
            include_docstrings=config.docstring_type_hints,
            include_private=config.include_private,
            include_type_comments=config.include_type_comments,
            infer_property_types=config.infer_property_types,
            export_less=config.export_less,
            importance_patterns=dict(config.importance_patterns),
        ),
        truncation=TruncationConfig(
            max_docstring_length=config.max_docstring_length,
        ),
    )


class Processor(Protocol):
    """Protocol for stub processors."""

    def process(self, stub_result: StubResult) -> StubResult:
        """Process a stub result.

        Args:
            stub_result: Input stub result

        Returns:
            Processed stub result

        """
        ...


class SmartStubGenerator:
    """Main interface for generating smart stubs."""

    def __init__(
        self,
        *,
        # Path configuration
        output_dir: str | Path = "out",
        doc_dir: str | Path | None = None,
        search_paths: Sequence[str | Path] = (),
        modules: Sequence[str] = (),
        packages: Sequence[str] = (),
        files: Sequence[str | Path] = (),
        # Runtime configuration
        backend: Backend | str = Backend.AST,
        python_version: tuple[int, int] | None = None,
        interpreter: str | Path | None = None,
        no_import: bool = False,
        inspect: bool = False,
        parse_only: bool = False,
        ignore_errors: bool = True,
        verbose: bool = False,
        quiet: bool = True,
        parallel: bool = True,
        max_workers: int | None = None,
        # Processing configuration
        include_docstrings: bool = True,
        include_private: bool = False,
        include_type_comments: bool = True,
        infer_property_types: bool = True,
        export_less: bool = False,
        importance_patterns: Mapping[str, float] | None = None,
        importance_keywords: set[str] | None = None,
        # Truncation configuration
        max_sequence_length: int | None = None,
        max_string_length: int | None = None,
        max_docstring_length: int | None = None,
        max_file_size: int | None = None,
        truncation_marker: str | None = None,
    ) -> None:
        """Initialize the stub generator with configuration.

        Args:
            output_dir: Directory to write stubs to
            doc_dir: Directory containing .rst documentation
            search_paths: Module search paths
            modules: Module names to process
            packages: Package names to process recursively
            files: Specific files to process
            backend: Stub generation backend (AST, MYPY, or HYBRID)
            python_version: Python version to target
            interpreter: Python interpreter to use
            no_import: Don't import modules
            inspect: Use runtime inspection
            parse_only: Only parse, no semantic analysis
            ignore_errors: Continue on errors
            verbose: Show detailed output
            quiet: Minimal output
            parallel: Use parallel processing
            max_workers: Maximum worker threads
            include_docstrings: Include docstrings in stubs
            include_private: Include private symbols
            include_type_comments: Include type comments
            infer_property_types: Try to infer property types
            export_less: Don't export imported names
            importance_patterns: Patterns for importance scoring
            importance_keywords: Keywords indicating importance
            max_sequence_length: Maximum sequence length
            max_string_length: Maximum string length
            max_docstring_length: Maximum docstring length
            max_file_size: Maximum file size
            truncation_marker: Marker for truncated content

        """
        # Convert backend string to enum
        if isinstance(backend, str):
            backend = Backend[backend.upper()]

        # Create configuration objects
        self.config = StubGenConfig(
            paths=PathConfig(
                output_dir=Path(output_dir),
                doc_dir=Path(doc_dir) if doc_dir else None,
                search_paths=[Path(p) for p in search_paths],
                modules=list(modules),
                packages=list(packages),
                files=[Path(f) for f in files],
            ),
            runtime=RuntimeConfig.create(
                backend=backend,
                python_version=python_version,
                interpreter=interpreter,
                no_import=no_import,
                inspect=inspect,
                parse_only=parse_only,
                ignore_errors=ignore_errors,
                verbose=verbose,
                quiet=quiet,
                parallel=parallel,
                max_workers=max_workers,
            ),
            processing=ProcessingConfig(
                include_docstrings=include_docstrings,
                include_private=include_private,
                include_type_comments=include_type_comments,
                infer_property_types=infer_property_types,
                export_less=export_less,
                importance_patterns=dict(importance_patterns or {}),
                importance_keywords=set(importance_keywords or set()),
            ),
            truncation=TruncationConfig(
                max_sequence_length=max_sequence_length or 4,
                max_string_length=max_string_length or 17,
                max_docstring_length=max_docstring_length or 150,
                max_file_size=max_file_size or 3_000,
                truncation_marker=truncation_marker or "...",
            ),
        )

        # Configure logging
        if verbose:  # Conditional logging based on verbosity
            logger.remove()
            logger.add(
                sys.stderr,
                format="<blue>{time:HH:mm:ss}</blue> | {message}",
                level="DEBUG",
                catch=True,
            )
        elif not quiet:  # Log INFO if not quiet and not verbose
            logger.remove()
            logger.add(
                sys.stderr,
                format="<blue>{time:HH:mm:ss}</blue> | {message}",
                level="INFO",
                catch=True,
            )
        # No logging if quiet and not verbose

        # Initialize processors
        self.processors: list[Processor] = [
            DocstringProcessor(
                style="google",
                max_length=self.config.truncation.max_docstring_length,
                preserve_sections=["Args", "Returns", "Yields", "Raises"],
            ),
            ImportanceProcessor(
                config=ImportanceConfig(
                    patterns=dict(self.config.processing.importance_patterns),
                    keywords=self.config.processing.importance_keywords,
                )
            ),
            ImportProcessor(),
        ]

    def _initialize_backend(self) -> StubBackend:
        """Initialize the appropriate backend based on configuration.

        Returns:
            Initialized backend

        """
        if self.config.runtime.backend == Backend.AST:
            return ASTBackend(self.config)
        if self.config.runtime.backend == Backend.MYPY:
            return MypyBackend(self.config)
        msg = f"Unknown backend: {self.config.runtime.backend}"
        raise ConfigError(msg, ErrorCode.CONFIG_VALIDATION_ERROR)

    def generate(self, *, overwrite: bool = False) -> None:
        """Mirror the configured files relative to their common parent."""
        files = self.config.paths.files
        if not files:
            return
        paths = {p: Path(abspath(p)) for p in files}
        root = commonpath([p.parent for p in paths.values()])
        outputs = {
            p: self.config.paths.output_dir / path.relative_to(root).with_suffix(".pyi") for p, path in paths.items()
        }
        backend = self._initialize_backend()

        def render(source: Path) -> str:
            result = asyncio.run(backend.generate_stub(source))
            if isinstance(result, str):
                return result
            for processor in self.processors:
                result = processor.process(result)
            return result.stub_content

        _write_stubs(outputs, render, overwrite=overwrite, keep_going=self.config.runtime.ignore_errors)
        logger.info("Stub generation completed successfully")

    def generate_for_file(self, file_path: str | Path) -> StubResult:
        """Generate stub for a single file.

        Args:
            file_path: Path to the Python file

        Returns:
            Generated stub result

        """
        # TODO: Implement single file stub generation
        raise NotImplementedError

    def generate_for_module(self, module_name: str) -> StubResult:
        """Generate stub for a module by name.

        Args:
            module_name: Fully qualified module name

        Returns:
            Generated stub result

        """
        # TODO: Implement module stub generation
        raise NotImplementedError


async def generate_stub(
    source_path: PathLike,
    output_path: PathLike | None = None,
    backend: Literal["ast", "mypy"] = "ast",
    config: StubConfig | None = None,
    *,
    overwrite: bool = False,
) -> StubResult:
    """Generate a type stub for a Python source file.

    Args:
        source_path: Path to the source file
        output_path: Optional path to write the stub file
        backend: Backend to use for stub generation ("ast" or "mypy")
        config: Optional configuration for stub generation
        overwrite: Replace an existing stub, never the source

    Returns:
        StubResult containing the generated stub and metadata

    Raises:
        ValueError: If the specified backend is not supported

    """
    source_path = Path(source_path)
    if output_path is not None:
        check_output(output_path, [source_path], overwrite=overwrite)

    # Convert StubConfig to StubGenConfig for backend
    if config is None:
        stub_gen_config = StubGenConfig(paths=PathConfig(), runtime=RuntimeConfig())
    else:
        stub_gen_config = _convert_to_stub_gen_config(config)

    # Initialize backend
    backend_obj: StubBackend
    if backend == "ast":
        backend_obj = ASTBackend(stub_gen_config)
    elif backend == "mypy":
        backend_obj = MypyBackend(stub_gen_config)
    else:
        msg = f"Unsupported backend: {backend}"
        raise ValueError(msg)

    # Generate stub
    result = await backend_obj.generate_stub(source_path)
    if not isinstance(result, StubResult):
        msg = f"Expected StubResult, got {type(result)}"
        raise TypeError(msg)

    # Write stub if output path is specified
    if output_path is not None:
        with atomic_output(output_path, inputs=[source_path], overwrite=overwrite) as temp:
            temp.write_text(result.stub_content, encoding="utf-8")

    return result


# Configure default logging
setup_logging()

# Version information
__version__ = version("twat_coding")
__author__ = "Adam Twardoch"
__license__ = "MIT"

__all__ = [
    "ASTBackend",
    "ASTError",
    "ArgInfo",
    "Backend",
    "ClassInfo",
    "ConfigError",
    "ErrorCode",
    "FunctionInfo",
    "ImportanceLevel",
    "ModuleInfo",
    "MyPyError",
    "MypyBackend",
    "RuntimeConfig",
    "SmartStubGenerator",
    "StubBackend",
    "StubConfig",
    "StubGenConfig",
    "StubGenerationError",
    "StubResult",
    "generate_stub",
]
