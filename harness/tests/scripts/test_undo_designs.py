"""Unit tests for static classification of undo implementations.

Usage: Run with ``uv run pytest tests/scripts/test_undo_designs.py``.
"""

import pytest
from scripts.undo_designs import design


def test_design_recognizes_restoring_a_saved_whole_state():
    source = """
class Box:
    def __init__(self):
        self._state = {}
        self._history = []
    def undo(self):
        self._state = self._history.pop()
"""

    assert design(source) == "state save"


def test_design_recognizes_inverse_method_calls_and_entry_reversal():
    opposite = """
class Box:
    def __init__(self):
        self._state = 0
    def add(self, amount):
        self._state += amount
    def remove(self, amount):
        self._state -= amount
    def undo(self):
        self.remove(1)
"""
    entries = """
class Box:
    def __init__(self):
        self._state = {}
    def undo(self):
        self._state["key"] = self._old_value
"""

    assert design(opposite) == "opposite"
    assert design(entries) == "entries"


@pytest.mark.parametrize(
    ("source", "expected"),
    [("class Box:\n    pass\n", "no undo"), ("def broken(:\n", "unparsable")],
)
def test_design_reports_missing_or_unparsable_undo(source, expected):
    assert design(source) == expected
