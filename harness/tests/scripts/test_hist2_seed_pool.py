"""Unit tests for all-sample progress aggregation across writer groups.

Usage: Run with ``uv run pytest tests/scripts/test_hist2_seed_pool.py``.
"""

from scripts.hist2_seed_pool import per_sample


def test_per_sample_counts_initial_failures_as_zero():
    assert per_sample({"samples": 4, "trials": 2, "passing_samples": 2, "mean": 3.0}) == 1.5


def test_per_sample_returns_zero_when_no_samples_or_edit_trials_exist():
    assert per_sample(None) == 0.0
    assert per_sample({"samples": 0, "trials": 0, "passing_samples": 0, "mean": 0}) == 0.0
