# twat-coding

Code analysis helpers for the [twat](https://pypi.org/project/twat/) collection. The main tool, `pystubnik`, turns Python source into compact stubs that keep imports, signatures, docstrings and module constants and drop function bodies, which is useful for showing a codebase to a language model without spending the whole context window on it.

## Installation

Requires Python 3.12 or later.

```bash
uv pip install twat-coding
```

## Command line

```bash
twat-coding version
twat-coding pystubnik generate path/to/file.py --output-path=file.pyi
twat-coding pystubnik generate path/to/file.py --output-path=file.pyi --overwrite
twat-coding pystubnik generate-dir path/to/package --output-dir=stubs
twat-coding imports path/to/file.py
```

Without an output option, `generate` writes `file.pyi` beside the source and `generate-dir` writes to `stubs/` inside the input directory. `twat coding ...` takes the same arguments, and `twat-coding-version`, `twat-coding-pystubnik` and `twat-coding-imports` are shortcuts.

Use full option names. Both `--output-path` and `--output_path` work. Numeric-looking paths such as `2024_01` stay text. Unknown options and `--help` stop the command before it writes anything.

Existing stubs require `--overwrite`. Passing `--overwrite=false` keeps them protected. Each batch checks every destination against all its sources first. Even with overwrite enabled, an output cannot be an input or a link to one. Directory generation keeps relative folders. If a source fails to parse, the command names it and exits nonzero. Successfully generated files remain available.

## Python

```python
from pathlib import Path

from twat_coding import StubConfig, StubGenerator

source = Path("path/to/file.py")
config = StubConfig(input_path=source.parent, include_private=False)
print(StubGenerator(config).generate_stub(source))
```

## Limits

`StubGenerator` currently omits `*args`, `**kwargs`, keyword-only and positional-only parameters, decorators and `async def` functions. The `mypy` backend is not implemented.

## Development

```bash
uvx hatch test
uvx ruff check --no-fix src tests
uvx ruff format --check src tests
uv build
```

Releases are cut from `vMAJOR.MINOR.PATCH` git tags, see `publish.sh`.

## License

MIT
