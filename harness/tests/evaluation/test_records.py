"""Unit tests for strict scalar validation in exported evaluation records.

Usage: Run with ``uv run pytest tests/evaluation/test_records.py``.
"""

import pytest

from harness.evaluation.records import EvaluationError, cost, identifier, integer, read_json


def test_identifier_rejects_paths_and_reserved_platform_names():
    assert identifier("task_1", "task") == "task_1"
    for value in ("../task", "CON", "has space"):
        with pytest.raises(EvaluationError):
            identifier(value, "task")


def test_integer_rejects_booleans_and_values_below_minimum():
    assert integer(2, "count", minimum=1) == 2
    for value in (True, 0, 1.5):
        with pytest.raises(EvaluationError):
            integer(value, "count", minimum=1)


def test_cost_accepts_null_but_rejects_invalid_or_nonfinite_values():
    cost(None, "tokens")
    cost(1.25, "seconds")
    for value in (-1, float("nan"), float("inf"), True):
        with pytest.raises(EvaluationError):
            cost(value, "cost")
    with pytest.raises(EvaluationError):
        cost(1.5, "tokens", integral=True)


def test_read_json_rejects_duplicate_keys_and_nonstandard_numbers():
    with pytest.raises(EvaluationError, match="Duplicate JSON key"):
        read_json('{"x": 1, "x": 2}')
    with pytest.raises(EvaluationError, match="Nonstandard JSON constant"):
        read_json('{"x": NaN}')
