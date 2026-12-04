"""Unit tests for the noisy-label ceiling calculations.

Usage: Run with ``uv run pytest tests/scripts/test_noise_ceiling.py``.
"""

import random

from scripts.noise_ceiling import accuracy, noisy_labels


def test_accuracy_ignores_ties_and_counts_matching_pair_order():
    programs = {
        "task": {
            "a": (1.0, 0.1),
            "b": (2.0, 0.8),
            "c": (2.0, 0.2),
        }
    }
    labels = {"task": {"a": 0.0, "b": 1.0, "c": 1.0}}

    assert accuracy(programs, labels) == (1.0, 2)


def test_noisy_labels_are_reproducible_for_a_fixed_random_generator():
    programs = {
        "task": {
            "a": (1.0, 0.1),
            "b": (2.0, 0.8),
            "c": (3.0, 0.2),
        }
    }

    assert noisy_labels(programs, 0.5, random.Random(7)) == noisy_labels(
        programs, 0.5, random.Random(7)
    )
