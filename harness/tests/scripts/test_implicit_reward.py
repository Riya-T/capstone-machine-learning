"""Unit tests for task-resampled implicit-reward accuracy intervals.

Usage: Run with ``uv run pytest tests/scripts/test_implicit_reward.py``.
"""

from scripts.implicit_reward import accuracy_interval


def test_accuracy_interval_is_seeded_and_resamples_complete_task_groups():
    rows = [
        {"task_id": "a", "correct": True},
        {"task_id": "a", "correct": True},
        {"task_id": "b", "correct": False},
    ]

    estimate, low, high = accuracy_interval(rows, lambda row: row["correct"], 100, 4)

    assert estimate == 2 / 3
    assert (low, high) == (0.0, 1.0)
    assert (low, high) == accuracy_interval(
        rows, lambda row: row["correct"], 100, 4
    )[1:]
