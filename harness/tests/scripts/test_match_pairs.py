"""Unit tests for per-task pair matching and overlength exclusions.

Usage: Run with ``uv run pytest tests/scripts/test_match_pairs.py``.
"""

from collections import Counter

from scripts.match_pairs import match_rows


def test_match_rows_keeps_source_order_and_reports_short_tasks():
    rows = [
        {"task_id": "a", "length": 2, "id": "a1"},
        {"task_id": "b", "length": 8, "id": "b1"},
        {"task_id": "a", "length": 3, "id": "a2"},
        {"task_id": "a", "length": 1, "id": "a3"},
    ]

    kept, too_long, short = match_rows(rows, Counter(a=2, b=1), lambda row: row["length"], 4)

    assert [row["id"] for row in kept] == ["a1", "a2"]
    assert too_long == {"b": 1}
    assert short == {"b": (0, 1)}
