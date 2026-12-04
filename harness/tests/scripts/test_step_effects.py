"""Unit tests for the one-way program-share calculation.

Usage: Run with ``uv run pytest tests/scripts/test_step_effects.py``.
"""

from scripts.step_effects import program_share


def test_program_share_is_zero_when_programs_have_identical_outcomes():
    assert program_share([[1, 0], [1, 0]]) == 0


def test_program_share_increases_when_outcomes_are_separated_by_program():
    assert program_share([[1, 1], [0, 0]]) == 1


def test_program_share_returns_none_when_variance_cannot_be_split():
    assert program_share([[1, 0]]) is None
    assert program_share([[1], [0]]) is None
    assert program_share([[1, 1], [1, 1]]) is None
