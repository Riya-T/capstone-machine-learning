"""Unit tests for human-readable evaluation report labeling.

Usage: Run with ``uv run pytest tests/evaluation/test_report.py``.
"""

from harness.evaluation.report import json_text, render_markdown


def test_report_marks_fixture_data_and_renders_unknown_metrics_explicitly():
    report = render_markdown(
        {
            "purpose": "fixture",
            "reference": "base",
            "methods": {
                "base": {
                    "metrics": {
                        "initial_correctness": {"estimate": None},
                        "change_completion": {"estimate": None},
                        "change_completion_initially_correct": {"estimate": None},
                        "whole_sequence_success": {"estimate": None},
                    },
                    "counts": {"trajectories_planned": 1, "trajectories_resolved": 0},
                    "all_generated_source_descriptives": {
                        "fields": {
                            "source_lines": {
                                "family_weighted_known_mean": None,
                                "missing_samples": 1,
                            },
                            "python_documentation_density": {
                                "family_weighted_known_mean": None,
                                "missing_samples": 1,
                            },
                        }
                    },
                    "initial_source_descriptives": {
                        "fields": {
                            "source_lines": {
                                "family_weighted_known_mean": None,
                                "missing_samples": 1,
                            },
                            "python_documentation_density": {
                                "family_weighted_known_mean": None,
                                "missing_samples": 1,
                            },
                        }
                    },
                    "costs": {
                        "tokens_in": {"known_total": 0, "missing_records": 0},
                        "tokens_out": {"known_total": 0, "missing_records": 0},
                        "wall_s": {"known_total": 0.0, "missing_records": 0},
                    },
                }
            },
            "comparisons": [],
            "bootstrap": {"confidence": 0.95},
            "notes": [],
        }
    )

    assert "SYNTHETIC FIXTURE" in report
    assert "unavailable" in report
    assert json_text({"kind": "fixture"}).endswith("\n")
