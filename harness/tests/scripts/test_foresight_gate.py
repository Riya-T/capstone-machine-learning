"""Unit tests for aggregation of program-level foresight scores.

Usage: Run with ``uv run pytest tests/scripts/test_foresight_gate.py``.
"""

from scripts.foresight_gate import program_mean


def test_program_mean_averages_repetitions_within_each_sequence_then_sequences():
    assert program_mean([[1, 3], [2, 4]]) == 2.5
