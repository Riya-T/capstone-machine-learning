"""Unit tests for deterministic, immutable evaluation artifact publishing.

Usage: Run with ``uv run pytest tests/evaluation/test_artifacts.py``.
"""

import json

import pytest

from harness.evaluation.artifacts import (
    WORKFLOW_FILES,
    csv_bytes,
    encoded,
    publish_bundle,
    purpose_label,
)
from harness.evaluation.records import EvaluationError


def test_json_and_csv_serialization_are_deterministic_and_safe():
    assert encoded({"b": 2, "a": 1}) == b'{\n  "a": 1,\n  "b": 2\n}\n'
    assert csv_bytes([{"note": "=SUM(A1:A2)", "count": 2}], ["note", "count"]) == (
        b"note,count\r\n'=SUM(A1:A2),2\r\n"
    )


def test_purpose_labels_distinguish_heldout_and_fixture_evidence():
    assert purpose_label({"purpose": "heldout"}) == "Held-out saved outcomes"
    assert "SYNTHETIC FIXTURE" in purpose_label({"purpose": "fixture"})


def test_publish_bundle_writes_manifest_with_file_checksums(tmp_path):
    files = {name: b"artifact\n" for name in WORKFLOW_FILES["review_summary"]}

    paths = publish_bundle("review_summary", files, tmp_path, source_hash="a" * 64)

    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["complete"] is True
    assert manifest["source_report_sha256"] == "a" * 64
    assert set(paths) == set(files) | {"manifest.json"}


def test_publish_bundle_refuses_incomplete_or_conflicting_bundles(tmp_path):
    with pytest.raises(EvaluationError, match="Unknown derived bundle"):
        publish_bundle("review_summary", {"report.md": b"partial"}, tmp_path)

    files = {name: b"artifact\n" for name in WORKFLOW_FILES["review_summary"]}
    (tmp_path / "analysis.json").write_bytes(b"old")
    with pytest.raises(EvaluationError, match="Refusing to overwrite"):
        publish_bundle("review_summary", files, tmp_path)
    assert not (tmp_path / "report.md").exists()
