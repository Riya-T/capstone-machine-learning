"""Unit tests for validation of model-generated design-hint examples.

Usage: Run with ``uv run pytest tests/scripts/test_reflect_example.py``.
"""

from scripts.reflect_example import accept


def test_accept_returns_a_hint_with_one_parseable_example_class():
    answer = """\
## Hint
Write a small catalog class.
```python
class Catalog:
    def add_item(self, item):
        self.items.append(item)
```
"""

    hint, reason = accept(answer, {"forbidden"})

    assert hint is not None
    assert reason == "ok"


def test_accept_rejects_missing_hint_or_forbidden_prompt_terms():
    assert accept("No section", set()) == (None, "no Hint section")
    answer = "## Hint\nUse forbidden names.\n```python\nclass Catalog: pass\n```"
    hint, reason = accept(answer, {"forbidden"})
    assert hint is None
    assert reason == "names forbidden"
