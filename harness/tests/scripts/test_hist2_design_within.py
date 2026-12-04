"""Unit tests for paired comparisons between writer design groups.

Usage: Run with ``uv run pytest tests/scripts/test_hist2_design_within.py``.
"""

from scripts.hist2_design_within import compare


def test_compare_reports_no_shared_tasks_without_inventing_a_difference():
    result = compare(
        {"writer-a": {}, "writer-b": {}},
        [],
        "writer-a",
        "plain",
        "writer-b",
        "snapshot",
        n=10,
        seed=3,
    )

    assert result == "writer-a plain vs writer-b snapshot: no shared tasks"


def test_compare_uses_only_tasks_with_both_design_groups():
    data = {
        "writer-a": {"task-1": {"plain": [3.0]}},
        "writer-b": {"task-1": {"snapshot": [1.0]}},
    }

    result = compare(
        data, ["task-1"], "writer-a", "plain", "writer-b", "snapshot", n=20, seed=3
    )

    assert "writer-a plain minus writer-b snapshot: +2.00" in result
    assert "1 tasks" in result
