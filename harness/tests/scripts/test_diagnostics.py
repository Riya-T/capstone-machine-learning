"""Unit tests for task headroom, ranking, and variance diagnostics.

Usage: Run with ``uv run pytest tests/scripts/test_diagnostics.py``.
"""

import pytest
from scripts.diagnostics import headroom, pearson, ranks, top_k_gain


def test_top_k_gain_splits_ties_and_compares_with_the_population_mean():
    assert top_k_gain([3, 3, 1], [0, 4, 0], 1) == pytest.approx(2 / 3)


def test_headroom_requires_two_programs_and_two_sequences():
    rows = headroom({"task": {"a": [[0, 0], [1, 1]], "b": [[1, 1], [0, 0]]}})

    assert rows["task"] == pytest.approx((-0.5, -0.5, 0.0))
    assert headroom({"one": {"a": [[1], [0]]}}) == {}


def test_ranks_average_ties_and_pearson_handles_constant_inputs():
    assert ranks([3, 1, 1]) == [2.0, 0.5, 0.5]
    assert pearson([1, 2], [2, 4]) == pytest.approx(1.0)
    assert pearson([1, 1], [2, 4]) is None
