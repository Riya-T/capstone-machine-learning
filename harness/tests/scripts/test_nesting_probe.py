"""Unit tests for static nesting detection and placebo/treatment transforms.

Usage: Run with ``uv run pytest tests/scripts/test_nesting_probe.py``.
"""

import ast

from scripts.nesting_probe import nested, variants

SOURCE = """\
class Counter:
    def __init__(self):
        self.value = 0

    def add(self, amount):
        self.value += amount

    def add_twice(self, amount):
        self.add(amount)
        self.add(amount)
"""


def test_nested_finds_public_composition_through_state_changing_methods():
    assert nested(SOURCE) == {"add_twice"}


def test_variants_remove_nested_calls_only_in_the_treatment_program():
    placebo, treatment, private_names = variants(SOURCE)

    assert private_names == ["_add"]
    assert nested(placebo) == {"add_twice"}
    assert not nested(treatment)
    ast.parse(placebo)
    ast.parse(treatment)
