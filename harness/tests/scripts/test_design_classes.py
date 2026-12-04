"""Unit tests for the history-suite design classifier.

Usage: Run with ``uv run pytest tests/scripts/test_design_classes.py``.
"""

from scripts.design_classes import classify, source


def test_classifies_operation_logs_and_state_snapshots():
    logged = """
class Ledger:
    def add(self, value):
        self._history.append(value)
"""
    snapshot = """
import copy
class Ledger:
    def add(self, value):
        state = copy.deepcopy(self._state)
        state.append(value)
        self._state = state
"""

    assert classify(logged) == "log"
    assert classify(snapshot) == "snapshot"


def test_plain_or_invalid_programs_are_classified_as_plain():
    code = "class Ledger:\n    def add(self, value):\n        self._state.append(value)\n"
    assert classify(code) == "plain"
    assert classify("def broken(:\n    pass") == "plain"


def test_source_joins_multifile_programs_and_decodes_bytes():
    assert source({"a.py": b"x = 1", "b.py": b"y = 2"}) == "x = 1\ny = 2"
    assert source(b"\xff") == "\ufffd"
