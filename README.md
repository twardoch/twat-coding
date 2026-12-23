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
twat-coding pystubnik generate path/to/file.py --output_path=file.pyi
twat-coding pystubnik generate-dir path/to/package --output_dir=stubs
twat-coding imports path/to/file.py
```

Without an output option, `generate` writes `file.pyi` beside the source and `generate-dir` writes to `stubs/` inside the input directory. `twat coding ...` takes the same arguments, and `twat-coding-version`, `twat-coding-pystubnik` and `twat-coding-imports` are shortcuts.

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
