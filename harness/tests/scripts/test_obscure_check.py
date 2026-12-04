"""Unit tests for obscured-program diagnostics.

Usage: Run with ``uv run pytest tests/scripts/test_obscure_check.py``.
"""

from types import SimpleNamespace

from scripts.obscure_check import failed, renamed


def test_failed_combines_public_and_private_initial_failures():
    result = SimpleNamespace(
        public=SimpleNamespace(
            cases=[SimpleNamespace(node_id="public.py::test_public", outcome="failed")]
        ),
        initial=SimpleNamespace(
            cases=[
                SimpleNamespace(node_id="initial.py::test_private", outcome="failed"),
                SimpleNamespace(node_id="initial.py::test_passes", outcome="passed"),
            ]
        ),
    )

    assert failed(result) == ["test_public", "test_private"]


def test_renamed_counts_distinct_private_attributes_and_local_names():
    program = {
        "module.py": b"""\
class Example:
    def run(self, value):
        self.data = value
        _private = 1
        local = self.data
        return _private + local
"""
    }

    assert renamed(program) == {"private names": 1, "data attributes": 1, "locals": 1}
