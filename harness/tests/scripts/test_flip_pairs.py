"""Unit tests for preserving and reversing preference-pair labels.

Usage: Run with ``uv run pytest tests/scripts/test_flip_pairs.py``.
"""

from scripts.flip_pairs import transform_pair


def test_transform_pair_reverses_all_paired_fields_and_margin_without_mutating_input():
    original = {
        "chosen": "A",
        "rejected": "B",
        "chosen_id": "a",
        "rejected_id": "b",
        "chosen_scores": [[2]],
        "rejected_scores": [[1]],
        "margin": 1.5,
    }

    transformed = transform_pair(original, True)

    assert transformed["chosen"] == "B"
    assert transformed["rejected"] == "A"
    assert transformed["chosen_id"] == "b"
    assert transformed["chosen_scores"] == [[1]]
    assert transformed["margin"] == -1.5
    assert transformed["flipped"] is True
    assert original["chosen"] == "A"


def test_transform_pair_records_unflipped_rows_without_changing_labels():
    transformed = transform_pair({"chosen": "A", "rejected": "B"}, False)

    assert transformed == {"chosen": "A", "rejected": "B", "flipped": False}
