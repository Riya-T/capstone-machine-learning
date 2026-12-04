"""Unit tests for per-trial ablation scoring and aggregation.

Usage: Run with ``uv run pytest tests/scripts/test_ablation_compare.py``.
"""

from types import SimpleNamespace

from scripts.ablation_compare import effect, effect_cells, score, steps_of


def step(number, status, output=None):
    return SimpleNamespace(step=number, status=status, output_blob=output)


def test_score_stops_at_first_failure_and_marks_missing_or_infrastructure_trials():
    assert score([step(1, "success"), step(2, "fail_new")], 3) == 1
    assert score([step(1, "success")], 3) is None
    assert score([step(1, "infra_error")], 3) is None
    assert score([step(1, "success"), step(2, "success"), step(3, "success")], 3) == 3


def test_effect_weights_tasks_equally_and_formats_empty_result():
    result = effect({"one": [(1, 2)], "two": [(2, 4), (2, 4)]}, 100, 4)

    assert result[:4] == (2, 3, 1.5, 3.0)
    assert result[4][0] <= result[4][1]
    assert effect_cells(None) == "– | – | – | –"


def test_steps_of_keeps_only_comparison_fields():
    assert steps_of([step(1, "success", "blob")]) == [(1, "success", "blob")]
