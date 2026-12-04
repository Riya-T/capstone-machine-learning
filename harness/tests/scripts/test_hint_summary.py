"""Unit tests for grouping writer outcomes by their first-sample hint.

Usage: Run with ``uv run pytest tests/scripts/test_hint_summary.py``.
"""

from types import SimpleNamespace

from scripts.hint_summary import score_summary


def test_score_summary_groups_passes_and_scores_by_sample_hint():
    record = SimpleNamespace(
        task_id="task",
        candidates=[
            SimpleNamespace(sample_indices=(0, 2), candidate_id="a", initially_passed=True),
            SimpleNamespace(sample_indices=(1,), candidate_id="b", initially_passed=False),
        ],
    )

    passed, edited, task_scores = score_summary(
        [record],
        {"task": {"a": [[1, 3], [2, 4]], "b": [[0, 1]]}},
        ("", "snapshot"),
    )

    assert passed == {0: 1, 1: 0}
    assert edited[0]["task"] == [2.5]
    assert edited[1]["task"] == [0.5]
    assert task_scores["task"] == [2.5, 0.5]
