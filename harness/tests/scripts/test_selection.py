"""Unit tests for best-of-k selection and held-out task gains.

Usage: Run with ``uv run pytest tests/scripts/test_selection.py``.
"""

import pytest
from scripts.selection import best_score, task_gain


def test_best_score_averages_tied_programs():
    assert best_score([0.5, 1.0, 1.0], [1.0, 2.0, 4.0]) == 3.0


def test_task_gain_uses_other_sequence_and_caps_k():
    programs = {
        "a": [[0.0], [0.0]],
        "b": [[1.0], [1.0]],
    }

    assert task_gain(programs, k=8, probe=1) == pytest.approx(0.5)


def test_task_gain_skips_tasks_without_two_programs_or_sequences():
    assert task_gain({"a": [[1.0], [0.0]]}, k=2, probe=1) is None
    assert task_gain({"a": [[1.0]], "b": [[0.0]]}, k=2, probe=1) is None
