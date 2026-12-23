# TODO

- [ ] Render `*args`, `**kwargs`, keyword-only and positional-only parameters in stubs.
- [ ] Render decorators and `async def` functions in stubs.
- [ ] Honour `sort_imports=False` and `importance` settings in `StubGenerator`.
- [ ] Implement the `mypy` backend or remove it.

## Offline verification

From this checkout in the host tree, use an environment with the host distribution metadata and test dependencies installed.

```bash
PYTHONPATH="../../../src:src${PYTHONPATH:+:$PYTHONPATH}" python -m pytest
```
