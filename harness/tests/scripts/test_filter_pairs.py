"""Unit tests for pair-source extraction, cosmetic filtering, and repetition wins.

Usage: Run with ``uv run pytest tests/scripts/test_filter_pairs.py``.
"""

from scripts.filter_pairs import rep_wins, shape, source


def test_source_extracts_only_python_file_blocks():
    reply = "text\n```python file=main.py\nx = 1\n```\n```text\nignore\n```"
    assert source(reply) == "x = 1\n"


def test_shape_ignores_literals_and_local_names_but_preserves_structure():
    first = 'def total(items: list[int]) -> int:\n    label = "old"\n    return sum(items)\n'
    second = 'def total(values: list[str]) -> int:\n    label = "new"\n    return sum(values)\n'
    changed_structure = "def total(values):\n    return len(values)\n"

    assert shape(first) == shape(second)
    assert shape(first) != shape(changed_structure)


def test_rep_wins_counts_repetitions_with_a_strict_score_advantage():
    pair = {
        "chosen_scores": [[2, 1], [1, 1]],
        "rejected_scores": [[1, 1], [2, 0]],
    }

    assert rep_wins(pair) == 1
