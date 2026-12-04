"""Unit tests for cyclic construction of correctness preference pairs.

Usage: Run with ``uv run pytest tests/scripts/test_correctness_pairs.py``.
"""

from scripts.correctness_pairs import pair_rows


def test_pair_rows_cycles_passing_candidates_and_respects_the_failing_limit():
    rows = pair_rows(
        "task-a",
        "prompt",
        ["pass-1", "pass-2"],
        ["fail-1", "fail-2", "fail-3"],
        3,
        lambda candidate: f"program:{candidate}",
        "config-a",
    )

    assert [(row["chosen_id"], row["rejected_id"]) for row in rows] == [
        ("pass-1", "fail-1"),
        ("pass-2", "fail-2"),
        ("pass-1", "fail-3"),
    ]
    assert all(row["rule"] == "correctness" for row in rows)
    assert all(row["source"] == {"config": "config-a"} for row in rows)


def test_pair_rows_returns_no_preferences_when_no_candidate_passed():
    assert pair_rows("task-a", "prompt", [], ["fail"], 1, str, "config-a") == []
