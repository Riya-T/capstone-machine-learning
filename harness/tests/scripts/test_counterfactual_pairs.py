"""Unit tests for the counterfactual-pairs rewrite and its score bookkeeping.

Covers rewrite (Inline Method and Encapsulate Field), features, leading,
complete, pair_row and load_scores. The subcommands that need the sandbox or
a model (prepare, run, pairs) are not tested here.

Usage: Run with ``uv run pytest tests/scripts/test_counterfactual_pairs.py``.
"""

import json
from fractions import Fraction

import counterfactual_pairs
from counterfactual_pairs import complete, features, leading, load_scores, pair_row, rewrite
from nesting_probe import nested, private_state

# A flat program with public state: only Encapsulate Field applies.
PUBLIC = """class Bank:
    def __init__(self):
        self.balances = {}

    def deposit(self, name, amount):
        if amount <= 0:
            raise ValueError("amount")
        self.balances[name] = self.balances.get(name, 0) + amount

    def balance(self, name):
        return self.balances.get(name, 0)
"""

# The same program with private state: neither refactoring applies.
PRIVATE = PUBLIC.replace("self.balances", "self._balances")

# transfer calls the class's own state-changing methods: Inline Method applies.
NESTED = """class Bank:
    def __init__(self):
        self._balances = {}

    def deposit(self, name, amount):
        self._balances[name] = self._balances.get(name, 0) + amount

    def withdraw(self, name, amount):
        self._balances[name] = self._balances.get(name, 0) - amount

    def transfer(self, source, target, amount):
        self.withdraw(source, amount)
        self.deposit(target, amount)
"""


def run_bank(code, calls):
    """Execute code, make a Bank, apply calls and return its balances."""
    namespace = {}
    exec(code, namespace)
    bank = namespace["Bank"]()
    for method, *args in calls:
        getattr(bank, method)(*args)
    return {k: bank.balance(k) for k in ("a", "b")} if hasattr(bank, "balance") else bank


def test_rewrite_makes_public_state_private_and_keeps_behaviour():
    text, done = rewrite(PUBLIC)

    assert done == ["private"]
    assert private_state(text) is True
    assert "self._balances" in text and "self.balances" not in text
    calls = [("deposit", "a", 5), ("deposit", "b", 2), ("deposit", "a", 1)]
    assert run_bank(text, calls) == run_bank(PUBLIC, calls) == {"a": 6, "b": 2}


def test_rewrite_inlines_calls_to_other_changing_methods():
    assert nested(NESTED) == {"transfer"}

    text, done = rewrite(NESTED)

    assert done == ["inline"]
    assert not nested(text)
    original, rewritten = run_bank(NESTED, []), run_bank(text, [])
    for bank in (original, rewritten):
        bank.deposit("a", 10)
        bank.transfer("a", "b", 4)
    assert original._balances == rewritten._balances == {"a": 6, "b": 4}


def test_rewrite_returns_none_when_no_refactoring_applies():
    assert rewrite(PRIVATE) is None


def test_features_record_nesting_privacy_and_copy_class():
    assert features(PUBLIC) == {"nested": False, "private": False, "copy": "plain"}
    assert features(NESTED)["nested"] is True
    assert features(PRIVATE)["private"] is True


def test_leading_counts_successes_before_the_first_other_status():
    steps = [
        {"status": "success"},
        {"status": "success"},
        {"status": "failed"},
        {"status": "success"},
    ]

    assert leading(steps) == 2
    assert leading([]) == 0
    assert leading([{"status": "error"}]) == 0
    assert leading([{}]) == 0  # a step without a status is not a success


def test_complete_keeps_programs_with_both_arms_on_the_same_sequences():
    programs = [{"candidate": c} for c in ("both", "one_arm", "different", "too_few")]
    scores = {
        ("both", "original"): {"s1": 1, "s2": 0},
        ("both", "rewritten"): {"s1": 2, "s2": 0},
        ("one_arm", "original"): {"s1": 1, "s2": 0},
        ("different", "original"): {"s1": 1, "s2": 0},
        ("different", "rewritten"): {"s1": 1, "s3": 0},
        ("too_few", "original"): {"s1": 1},
        ("too_few", "rewritten"): {"s1": 1},
    }

    assert [m["candidate"] for m in complete(programs, scores)] == ["both"]


def test_pair_row_orders_the_sides_and_writes_an_exact_margin():
    base = {"task_id": "t", "prompt": "p"}
    chosen = {"text": "A", "id": "a", "scores": [[2], [1]], "mean": Fraction(3, 2)}
    rejected = {"text": "B", "id": "b", "scores": [[1], [1]], "mean": Fraction(1, 1)}

    row = pair_row(base, chosen, rejected, "counterfactual")

    assert row == {
        "task_id": "t",
        "prompt": "p",
        "chosen": "A",
        "rejected": "B",
        "chosen_id": "a",
        "rejected_id": "b",
        "rule": "counterfactual",
        "chosen_scores": [[2], [1]],
        "rejected_scores": [[1], [1]],
        "margin": "1/2",
    }
    assert base == {"task_id": "t", "prompt": "p"}  # base is not modified


def test_load_scores_indexes_trials_by_candidate_arm_and_sequence(tmp_path, monkeypatch):
    monkeypatch.setattr(counterfactual_pairs, "OUT", tmp_path)
    programs = [{"task": "t", "candidate": "c1"}]
    (tmp_path / "manifest.json").write_text(json.dumps({"programs": programs}))
    trials = [
        {"candidate": "c1", "arm": "original", "sequence": "s1", "score": 1, "steps": ["x"]},
        {"candidate": "c1", "arm": "rewritten", "sequence": "s1", "score": 2, "steps": ["y"]},
    ]
    (tmp_path / "trials.jsonl").write_text("".join(json.dumps(t) + "\n" for t in trials))

    loaded, scores, steps = load_scores()

    assert loaded == programs
    assert scores == {("c1", "original"): {"s1": 1}, ("c1", "rewritten"): {"s1": 2}}
    assert steps[("c1", "rewritten", "s1")] == ["y"]
