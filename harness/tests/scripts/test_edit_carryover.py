"""Unit tests for edit-size and function-change analysis.

Usage: Run with ``uv run pytest tests/scripts/test_edit_carryover.py``.
"""

from scripts.edit_carryover import carryover, functions, touched


def test_functions_extracts_top_level_and_class_methods():
    program = {
        "main.py": b"class Box:\n    def put(self):\n        return 1\n\n"
        b"def get():\n    return 2\n"
    }

    found = functions(program)

    assert set(found) == {"main.py:Box.put", "main.py:get"}


def test_touched_counts_changed_existing_functions_and_rejects_bad_syntax():
    before = {"main.py": b"def value():\n    return 1\n"}
    after = {"main.py": b"def value():\n    return 2\n\ndef added():\n    return 3\n"}

    assert touched(before, after) == 1
    assert touched(before, {"main.py": b"def broken(:\n"}) is None


def test_carryover_returns_none_for_too_few_programs_to_correlate():
    raw = {
        ("task", "a", 0): [(1, 0.0)],
        ("task", "a", 1): [(1, 0.0)],
        ("task", "b", 0): [(1, 1.0)],
        ("task", "b", 1): [(1, 1.0)],
    }

    result = carryover(raw)

    assert result["task"][1] is None
