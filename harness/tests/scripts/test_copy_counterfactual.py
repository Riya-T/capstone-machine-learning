"""Unit tests for the copy-on-write rewrite and the three-version bookkeeping.

Covers the small AST helpers, cow_variant (the rewritten text, that it keeps
the program's behaviour, that a failed call changes nothing, and each reason
it refuses a program), load, undo_counts and compare. The subcommands that
need the sandbox or a model (prepare, run, label, pairs) are not tested here.

Usage: Run with ``uv run pytest tests/scripts/test_copy_counterfactual.py``.
"""

import ast
import json

import copy_counterfactual
import pytest
from copy_counterfactual import (
    Unsafe,
    compare,
    cow_variant,
    is_dunder,
    load,
    names_in,
    self_attr_node,
    undo_counts,
)

# A rewritten (flat, private) program like those cow_variant gets: a public
# changing method that can fail halfway, a private reading helper, a reader
# and a static method.
PROGRAM = '''"""A small bank."""


class Bank:
    def __init__(self):
        self._balances = {}
        self._log = []

    def add_all(self, name, amounts):
        """Add every amount; each must be positive."""
        for amount in amounts:
            if amount <= 0:
                raise ValueError("amount")
            self._balances[name] = self._get(name) + amount
            self._log.append(amount)
        return self._get(name)

    def _get(self, name):
        return self._balances.get(name, 0)

    def balance(self, name):
        return self._balances.get(name, 0)

    @staticmethod
    def describe():
        return "bank"
'''


def make(code):
    """Execute code and return a new Bank from it."""
    namespace = {}
    exec(code, namespace)
    return namespace["Bank"]()


def test_is_dunder_recognizes_only_special_names():
    assert is_dunder("__init__")
    assert not is_dunder("_private")
    assert not is_dunder("__mangled")


def test_self_attr_node_matches_only_self_attributes_in_the_set():
    nodes = [ast.parse(text, mode="eval").body for text in ("self._a", "self._b", "other._a")]

    assert [self_attr_node(n, {"_a"}) for n in nodes] == [True, False, False]


def test_names_in_collects_variables_and_arguments():
    tree = ast.parse("def f(a, *, b):\n    c = a + b\n    return d")

    assert names_in(tree) == {"a", "b", "c", "d"}


def test_cow_variant_moves_state_into_one_dict_and_works_on_a_copy():
    text = cow_variant(PROGRAM)

    assert "import copy" in text.split("class Bank")[0]
    assert '        self._state = {}\n        self._state["balances"] = {}' in text
    assert "        new = copy.deepcopy(self._state)" in text
    assert '            new["balances"][name] = self._get(new, name) + amount' in text
    # the store goes before the return, which is the method's last statement
    assert "        self._state = new\n        return self._get(new, name)" in text
    # the helper takes the state as an argument; readers use self._state
    assert "    def _get(self, state, name):" in text
    assert '        return state["balances"].get(name, 0)' in text
    assert '        return self._state["balances"].get(name, 0)' in text
    assert '"""Add every amount; each must be positive."""' in text  # docstrings stay


def test_cow_variant_keeps_the_results_of_successful_calls():
    original, rewritten = make(PROGRAM), make(cow_variant(PROGRAM))

    for bank in (original, rewritten):
        assert bank.add_all("a", [1, 2]) == 3
        assert bank.add_all("b", [4]) == 4
    assert [rewritten.balance(k) for k in "ab"] == [original.balance(k) for k in "ab"]
    assert rewritten.describe() == "bank"


def test_cow_variant_makes_a_failed_call_change_nothing():
    original, rewritten = make(PROGRAM), make(cow_variant(PROGRAM))

    for bank in (original, rewritten):
        with pytest.raises(ValueError):
            bank.add_all("a", [5, -1])
    assert original.balance("a") == 5  # the original keeps the half-done change
    assert rewritten.balance("a") == 0
    assert rewritten._state == {"balances": {}, "log": []}


def test_cow_variant_appends_the_store_when_the_method_does_not_return():
    code = PROGRAM.replace("        return self._get(name)\n", "")

    text = cow_variant(code)
    bank = make(text)
    bank.add_all("a", [2])

    assert bank.balance("a") == 2
    assert "            self._log.append(amount)" not in text
    assert '            new["log"].append(amount)\n        self._state = new' in text


def test_cow_variant_does_not_import_copy_twice():
    text = cow_variant("import copy\n\n" + PROGRAM.split('"""\n\n\n', 1)[1])

    assert text.count("import copy") == 1


def test_cow_variant_uses_another_name_when_new_is_taken():
    code = PROGRAM.replace("for amount in amounts:", "new = 0\n        for amount in amounts:")

    text = cow_variant(code)

    assert "new_state = copy.deepcopy(self._state)" in text
    assert make(text).add_all("a", [3]) == 3


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (
            (
                "self._balances.get(name, 0)\n\n    def balance",
                "getattr(self, '_balances').get(name, 0)\n\n    def balance",
            ),
            "reflection",
        ),
        (("return self._balances.get(name, 0)\n\n    @", "yield 1\n\n    @"), "generators"),
        (
            ("        self._balances = {}\n        self._log = []\n", "        pass\n"),
            "no state attributes",
        ),
        (("self._log = []", "self._log = []\n        self._state = None"), "already has _state"),
        (
            (
                "return self._balances.get(name, 0)\n\n    @",
                "self._seen = True\n        return 0\n\n    @",
            ),
            "state set outside __init__",
        ),
        (
            (
                "        return self._balances.get(name, 0)\n\n    def balance",
                "        self._log.append(name)\n        return 0\n\n    def balance",
            ),
            "a private helper changes state",
        ),
        (
            ("self._get(name) + amount", "self.balance(name) + amount"),
            "a public method called inside a changing one",
        ),
        (
            (
                "        for amount in amounts:",
                "        def check(x):\n            return x\n        for amount in amounts:",
            ),
            "a nested function",
        ),
        (('"""A small bank."""', '"""A small bank."""\ncopy = None'), "the name copy is used"),
        (("self._log = []", "self.log = []\n        self._log = []"), "attribute names clash"),
    ],
)
def test_cow_variant_refuses_programs_it_cannot_rewrite_safely(change, reason):
    old, new = change
    assert PROGRAM.count(old) == 1
    code = PROGRAM.replace(old, new)

    with pytest.raises(Unsafe, match=reason):
        cow_variant(code)


def test_cow_variant_refuses_nested_programs():
    code = PROGRAM.replace(
        "    @staticmethod",
        "    def add_twice(self, name, amount):\n"
        "        self.add_all(name, [amount])\n"
        "        self.add_all(name, [amount])\n\n"
        "    @staticmethod",
    )

    with pytest.raises(Unsafe, match="nested"):
        cow_variant(code)


def write_rows(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def trial(candidate, arm, sequence, score, steps=()):
    return {
        "candidate": candidate,
        "arm": arm,
        "sequence": sequence,
        "score": score,
        "steps": list(steps),
    }


def test_load_keeps_programs_with_every_arm_on_the_same_sequences(tmp_path, monkeypatch):
    monkeypatch.setattr(copy_counterfactual, "OUT", tmp_path)
    manifest = tmp_path / "copy_manifest.json"
    programs = [{"task": "t", "candidate": c} for c in ("full", "no_copy", "uneven")]
    manifest.write_text(json.dumps({"programs": programs}))
    base = []
    for c in ("full", "no_copy", "uneven"):
        for arm in ("original", "rewritten"):
            base += [trial(c, arm, "s1", 1), trial(c, arm, "s2", 0)]
    write_rows(tmp_path / "trials.jsonl", base)
    extra = tmp_path / "copy_trials.jsonl"
    write_rows(
        extra,
        [
            trial("full", "copy", "s1", 2),
            trial("full", "copy", "s2", 1),
            trial("uneven", "copy", "s1", 2),
        ],
    )

    labelled, scores, steps = load(manifest=manifest, extra=(extra, tmp_path / "missing.jsonl"))

    assert [m["candidate"] for m in labelled] == ["full"]
    assert scores[("full", "copy")] == {"s1": 2, "s2": 1}
    assert ("uneven", "copy", "s1") in steps


def test_undo_counts_counts_reached_and_working_undo_steps_of_one_arm():
    undo_ok = {"kind": "undo", "status": "success"}
    undo_bad = {"kind": "undo", "status": "failed"}
    other = {"kind": "add", "status": "success"}
    steps = {
        ("c1", "copy", "s1"): [other, undo_ok],
        ("c1", "copy", "s2"): [undo_bad],
        ("c1", "original", "s1"): [undo_ok],
        ("not_labelled", "copy", "s1"): [undo_ok],
    }

    assert undo_counts([{"candidate": "c1"}], steps, "copy") == (1, 2)


def test_compare_reports_mean_difference_counts_and_sign_test():
    labelled = [
        {"candidate": "p1", "task": "t1"},
        {"candidate": "p2", "task": "t2"},
        {"candidate": "p3", "task": "t2"},
    ]
    scores = {
        ("p1", "original"): {"s": 0},
        ("p1", "copy"): {"s": 1},
        ("p2", "original"): {"s": 0},
        ("p2", "copy"): {"s": 1},
        ("p3", "original"): {"s": 1},
        ("p3", "copy"): {"s": 1},
    }

    text = compare(labelled, scores, "original", "copy")

    assert text.startswith("+0.67 (95% over 2 tasks ")
    assert "2 programs better copy, 0 better original, 1 ties" in text
    assert text.endswith("exact sign test p = 0.5000")
    low, high = (float(x) for x in text.split("tasks ")[1].split(")")[0].split(" to "))
    assert 0.5 <= low <= high <= 1.0  # task means are 1 and 0.5
