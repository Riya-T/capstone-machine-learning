"""Unit tests for no-overwrite publication of evidence files.

Usage: Run with ``uv run pytest tests/evaluation/test_storage.py``.
"""

import pytest

from harness.evaluation.records import EvaluationError
from harness.evaluation.storage import check_existing, publish_new


def test_publish_is_idempotent_for_identical_bytes_and_rejects_overwrites(tmp_path):
    path = tmp_path / "snapshot.json"

    assert check_existing(path, b"evidence") is False
    publish_new(path, b"evidence")
    assert check_existing(path, b"evidence") is True
    publish_new(path, b"evidence")
    with pytest.raises(EvaluationError, match="Refusing to overwrite"):
        publish_new(path, b"different")
    assert path.read_bytes() == b"evidence"


def test_publication_rejects_symlink_outputs(tmp_path):
    target = tmp_path / "target"
    target.write_bytes(b"evidence")
    link = tmp_path / "link"
    link.symlink_to(target)

    with pytest.raises(EvaluationError, match="Refusing symlinked output"):
        check_existing(link, b"evidence")
