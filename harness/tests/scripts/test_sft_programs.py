"""Unit tests for selecting passing programs for supervised fine-tuning.

Usage: Run with ``uv run pytest tests/scripts/test_sft_programs.py``.
"""

from types import SimpleNamespace

import pytest
from scripts.sft_programs import program_rows


def _sample(candidate_id, index):
    return SimpleNamespace(
        candidate_id=candidate_id, key=SimpleNamespace(sample_idx=index)
    )


def test_program_rows_deduplicates_candidates_and_applies_the_program_cap():
    samples = [_sample("a", 0), _sample("a", 1), _sample("b", 2), _sample("c", 3)]
    checks = {"a": True, "b": False, "c": True}

    rows = program_rows(
        "task",
        "prompt",
        samples,
        lambda cid: SimpleNamespace(passed=checks[cid]),
        lambda cid: f"source:{cid}",
        1,
    )

    assert rows == [
        {"task_id": "task", "candidate_id": "a", "prompt": "prompt", "completion": "source:a"}
    ]


def test_program_rows_can_select_only_samples_with_nonempty_design_hints():
    samples = [_sample("plain", 0), _sample("hinted", 1)]

    rows = program_rows(
        "task",
        "prompt",
        samples,
        lambda cid: SimpleNamespace(passed=True),
        str,
        None,
        hints=("", "snapshot"),
        hinted_only=True,
    )

    assert [row["candidate_id"] for row in rows] == ["hinted"]


def test_program_rows_reports_missing_initial_checks():
    with pytest.raises(SystemExit, match="initial check missing"):
        program_rows(
            "task",
            "prompt",
            [_sample("a", 0)],
            lambda _cid: None,
            str,
            1,
        )
