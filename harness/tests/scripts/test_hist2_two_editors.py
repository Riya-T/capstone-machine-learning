"""Unit tests for correlations used in the two-editor comparison.

Usage: Run with ``uv run pytest tests/scripts/test_hist2_two_editors.py``.
"""

import math

import pytest
from scripts.hist2_two_editors import pearson, within_task_r


def test_pearson_reports_correlation_and_undefined_constant_case():
    assert pearson([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)
    assert math.isnan(pearson([1, 1], [2, 4]))


def test_within_task_correlation_centres_each_task_and_is_seeded():
    data = {
        "one": [(1.0, 2.0), (2.0, 4.0), (3.0, 6.0)],
        "two": [(11.0, 22.0), (12.0, 24.0), (13.0, 26.0)],
    }

    result = within_task_r(data, n=200, seed=5)

    assert result == within_task_r(data, n=200, seed=5)
    assert result[0] == pytest.approx(1.0)
    assert result[1] <= result[2]
