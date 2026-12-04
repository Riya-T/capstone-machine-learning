"""Unit tests for cached later-change filtering of training rows.

Usage: Run with ``uv run pytest tests/scripts/test_drop_early.py``.
"""

from scripts import drop_early


def test_has_early_change_checks_all_program_fields_and_reuses_cached_results(monkeypatch):
    seen = []

    def is_early(program, task):
        seen.append((program, task))
        return b"early" in program["block0.py"]

    monkeypatch.setattr(drop_early, "implements_later_change", is_early)
    row = {
        "chosen": "```python\n# early\n```",
        "rejected": "```python\n# early\n```",
        "completion": "```python\n# later\n```",
    }
    cache = {}

    assert drop_early.has_early_change(row, "task", cache)
    assert len(seen) == 2
    assert len(cache) == 2
