"""Unit tests for task-bootstrap interval calculations.

Usage: Run with ``uv run pytest tests/scripts/test_eval_summary.py``.
"""

from scripts.eval_summary import percentile_interval


def test_percentile_interval_is_reproducible_and_resamples_task_rows():
    rows = [(0.0, 0.0), (1.0, 1.0), (2.0, 2.0)]

    first = percentile_interval(rows, n=500, seed=3)

    assert first == percentile_interval(rows, n=500, seed=3)
    assert first[0][0] <= first[0][1]
    assert first[1][0] <= first[1][1]
