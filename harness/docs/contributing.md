# Contributing code

## Documentation

Python implementation modules should begin with a docstring that explains
their responsibility. Add docstrings to public functions and classes when
their purpose, inputs, outputs, or failure behavior is not obvious from the
signature. Comments should explain non-obvious decisions rather than repeat
the code.

## Tests

Run the harness unit tests from `harness/`:

```bash
uv run pytest -rs
```

Add focused tests for the changed unit in `tests/`, near its related module.
Test important branches, edge cases, and error behavior with small fixtures;
integration tests are useful in addition to unit tests, not as a substitute
for them. Run the slow container tests when the change affects sandboxing:

```bash
uv run pytest -rs --slow
```

Run Ruff on implementation, tests, and scripts:

```bash
uv run ruff check src tests scripts
```

## Submitting

Keep code and project documents in the Git repository and submit changes
through the repository's normal Git/GitHub workflow. Do not rely on emailed
documents as the deliverable.
