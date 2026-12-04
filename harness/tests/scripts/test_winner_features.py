"""Unit tests for static program features and pairwise ranking helpers.

Usage: Run with ``uv run pytest tests/scripts/test_winner_features.py``.
"""

from scripts.winner_features import features, nesting, program_source


def test_features_count_structure_and_reject_syntax_errors():
    source = (
        '"""module"""\nclass Box:\n    def put(self, value):\n'
        "        if value:\n            return value\n        return None\n"
    )
    result = features(source)

    assert result is not None
    assert result["classes"] == 1
    assert result["functions and methods"] == 1
    assert result["docstrings"] == 1
    assert result["if statements"] == 1
    assert features("def broken(:\n") is None


def test_nesting_counts_nested_control_flow():
    import ast

    tree = ast.parse("if ready:\n    for item in items:\n        use(item)\n")
    assert nesting(tree) == 2


def test_program_source_joins_python_files_in_sorted_path_order():
    assert program_source({"z.py": b"last = 1", "a.txt": b"skip", "a.py": b"first = 1"}) == (
        "first = 1\nlast = 1"
    )
