"""Unit tests for scripts/copy_counterfactual.py (the copy-on-write rewrite,
loading and comparing the editor's trials, and the pair files).

All inputs are small synthetic programs, tmp_path files and fakes; nothing
touches the real store, sandbox or models.

Usage:
    uv run pytest tests/scripts/test_copy_counterfactual.py
"""

import ast
import hashlib
import json
import sys
from argparse import Namespace
from types import SimpleNamespace

import copy_counterfactual as cp
import pytest

from harness.models.parser import render_program

# A rewritten version (not nested, state set in __init__) with a public
# changing method that can fail halfway, one that returns early, a reader
# and a private helper.
PROGRAM = """\
class Shelf:
    def __init__(self):
        self.items = []
        self._limit = 3

    def add_all(self, names):
        for name in names:
            if self._full():
                raise ValueError("full")
            self.items.append(name)

    def remove(self, name):
        if name not in self.items:
            return False
        self.items.remove(name)
        return True

    def size(self):
        return len(self.items)

    def _full(self):
        return len(self.items) >= self._limit
"""


def shelf(code):
    """Execute program text and return a new instance of its Shelf class."""
    namespace = {}
    exec(compile(code, "<shelf>", "exec"), namespace)
    return namespace["Shelf"]()


def expr(src):
    """The AST node of one Python expression."""
    return ast.parse(src, mode="eval").body


# --- small helpers ---------------------------------------------------------


def test_unsafe_is_an_exception_carrying_its_reason():
    assert issubclass(cp.Unsafe, Exception)
    assert str(cp.Unsafe("nested")) == "nested"


@pytest.mark.parametrize(
    ("name", "expected"),
    [("__init__", True), ("__len__", True), ("_helper", False), ("__x", False), ("x__", False)],
)
def test_is_dunder_matches_only_special_method_names(name, expected):
    assert cp.is_dunder(name) is expected


@pytest.mark.parametrize(
    ("src", "expected"),
    [("self.items", True), ("self.other", False), ("box.items", False), ("self.items.x", False)],
)
def test_self_attr_node_matches_self_attributes_in_the_set(src, expected):
    assert cp.self_attr_node(expr(src), {"items"}) is expected


def test_names_in_collects_variables_and_arguments():
    fn = ast.parse("def f(a, b):\n    c = a + d\n    return c.e\n").body[0]

    assert cp.names_in(fn) == {"a", "b", "c", "d"}


# --- cow_variant -----------------------------------------------------------


def test_cow_variant_moves_the_state_into_one_dict():
    text = cp.cow_variant(PROGRAM)

    assert text.startswith("import copy\n")
    assert '        self._state = {}\n        self._state["items"] = []' in text
    assert 'self._state["limit"] = 3' in text
    assert '        return len(self._state["items"])' in text  # the reader


def test_cow_variant_makes_changing_methods_work_on_a_copy():
    text = cp.cow_variant(PROGRAM)

    assert text.count("        new = copy.deepcopy(self._state)") == 2  # add_all, remove
    assert '            new["items"].append(name)\n        self._state = new' in text
    # remove: stored before each return
    assert "            self._state = new\n            return False" in text
    assert "        self._state = new\n        return True" in text


def test_cow_variant_passes_the_state_to_private_helpers():
    text = cp.cow_variant(PROGRAM)

    assert "def _full(self, state):" in text
    assert 'return len(state["items"]) >= state["limit"]' in text
    assert "if self._full(new):" in text


def test_cow_variant_keeps_the_behaviour_of_calls_that_succeed():
    before, after = shelf(PROGRAM), shelf(cp.cow_variant(PROGRAM))
    for box in (before, after):
        box.add_all(["pen", "cup"])
        assert box.remove("pen") is True
        assert box.remove("lid") is False

    assert before.size() == after.size() == 1


def test_cow_variant_makes_a_failing_call_change_nothing():
    before, after = shelf(PROGRAM), shelf(cp.cow_variant(PROGRAM))
    for box in (before, after):
        with pytest.raises(ValueError):
            box.add_all(["a", "b", "c", "d"])

    assert before.size() == 3  # the original keeps the first three
    assert after.size() == 0


def test_cow_variant_names_the_copy_new_state_when_new_is_taken():
    code = PROGRAM.replace(
        "        for name in names:", "        new = list(names)\n        for name in new:"
    )

    assert "        new_state = copy.deepcopy(self._state)" in cp.cow_variant(code)


def test_cow_variant_adds_the_import_after_docstring_and_future_imports():
    code = '"""Shelf module."""\nfrom __future__ import annotations\n\n' + PROGRAM

    assert cp.cow_variant(code).split("\n")[:4] == [
        '"""Shelf module."""',
        "from __future__ import annotations",
        "",
        "import copy",
    ]


def test_cow_variant_does_not_import_copy_twice():
    assert cp.cow_variant("import copy\n\n" + PROGRAM).count("import copy") == 1


def changed(old, new):
    """PROGRAM with the text old replaced by new (which must occur)."""
    assert old in PROGRAM
    return PROGRAM.replace(old, new)


@pytest.mark.parametrize(
    ("code", "reason"),
    [
        (changed("len(self.items)\n", "len(getattr(self, 'items'))\n"), "reflection"),
        (PROGRAM + "\n    def each(self):\n        yield from self.items\n", "generators"),
        ("class A:\n    def __init__(self):\n        pass\n", "no state attributes"),
        (PROGRAM + "\n    def add_one(self, name):\n        self.add_all([name])\n", "nested"),
        (changed("self._limit = 3", "self._limit = 3\n        self._state = 1"), "already has"),
        (
            PROGRAM + "\n    def merge(self, other):\n        return other.items\n",
            "reached through another object",
        ),
        (PROGRAM + "\n    def mark(self):\n        self.flag = True\n", "state set outside"),
        (changed("self._limit = 3", "self._limit = 3\n        self._items = []"), "clash"),
        ("copy = None\n" + PROGRAM, "the name copy is used"),
        (PROGRAM + "\n    @classmethod\n    def make(cls):\n        return cls()\n", "classmethod"),
        (PROGRAM + "\n    def _reset(self):\n        self.items.clear()\n", "helper changes"),
        (PROGRAM + "\n    def handler(self):\n        return self.size\n", "used as a value"),
        (
            changed("self.items.append(name)", "self.items.append(name)\n            self.size()"),
            "a public method called inside a changing one",
        ),
        (
            changed(
                "        for name", "        def check(n):\n            return n\n        for name"
            ),
            "a nested function",
        ),
        (
            changed(
                "return len(self.items) >=", "state = self.items\n        return len(state) >="
            ),
            "name state taken",
        ),
        (PROGRAM + "\n    def clear(self): self.items.clear()\n", "one-line method"),
        (
            changed("        for name", "        new, new_state = 1, 2\n        for name"),
            "names new and new_state taken",
        ),
    ],
    ids=[
        "reflection",
        "generator",
        "no state",
        "nested",
        "has _state",
        "other object",
        "set outside init",
        "names clash",
        "copy name",
        "classmethod",
        "helper changes state",
        "method as value",
        "public call",
        "nested function",
        "state taken",
        "one-line method",
        "new taken",
    ],
)
def test_cow_variant_refuses_programs_it_cannot_rewrite_safely(code, reason):
    with pytest.raises(cp.Unsafe, match=reason):
        cp.cow_variant(code)


# --- load, undo_counts, compare --------------------------------------------


def trial(candidate, arm, sequence, score, steps=()):
    """One trials.jsonl row."""
    return {
        "candidate": candidate,
        "arm": arm,
        "sequence": sequence,
        "score": score,
        "steps": list(steps),
    }


def write_jsonl(path, rows):
    """Write rows as JSON lines."""
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_load_keeps_programs_with_every_arm_on_the_same_sequences(tmp_path, monkeypatch):
    programs = [{"task": "t", "candidate": c} for c in ("c1", "c2", "c3")]
    manifest = tmp_path / "copy_manifest.json"
    manifest.write_text(json.dumps({"programs": programs}))
    write_jsonl(
        tmp_path / "trials.jsonl",
        [
            trial(c, arm, s, 1)
            for c in ("c1", "c2", "c3")
            for arm in ("original", "rewritten")
            for s in ("s1", "s2")
        ],
    )
    extra = tmp_path / "copy_trials.jsonl"
    step = {"kind": "undo", "status": "success"}
    write_jsonl(
        extra,
        [
            trial("c1", "copy", "s1", 2, [step]),
            trial("c1", "copy", "s2", 0),
            trial("c3", "copy", "s1", 1),
        ],
    )
    monkeypatch.setattr(cp, "OUT", tmp_path)

    labelled, scores, steps = cp.load(cp.ARMS, manifest, (extra, tmp_path / "missing.jsonl"))

    assert labelled == programs[:1]  # c2 lacks the copy arm, c3 one of its sequences
    assert scores[("c1", "copy")] == {"s1": 2, "s2": 0}
    assert steps[("c1", "copy", "s1")] == [step]


def test_undo_counts_counts_undo_steps_of_the_arm_and_labelled_programs():
    labelled = [{"candidate": "c1"}]
    undo_ok, undo_bad = {"kind": "undo", "status": "success"}, {"kind": "undo", "status": "fail"}
    steps = {
        ("c1", "copy", "s1"): [{"kind": "add", "status": "success"}, undo_ok],
        ("c1", "copy", "s2"): [undo_bad],
        ("c1", "original", "s1"): [undo_ok],
        ("c2", "copy", "s1"): [undo_ok],
    }

    assert cp.undo_counts(labelled, steps, "copy") == (1, 2)


def scored(values):
    """Labelled programs and scores from {candidate: (task, score a, score b)},
    each score the same on sequences s1 and s2."""
    labelled = [{"task": t, "candidate": c} for c, (t, _, _) in values.items()]
    scores = {}
    for c, (_, a, b) in values.items():
        scores[(c, "a")] = {"s1": a, "s2": a}
        scores[(c, "b")] = {"s1": b, "s2": b}
    return labelled, scores


def test_compare_reports_a_constant_difference_exactly():
    labelled, scores = scored({"c1": ("t1", 1, 2), "c2": ("t2", 0, 1)})

    assert cp.compare(labelled, scores, "a", "b") == (
        "+1.00 (95% over 2 tasks +1.00 to +1.00); 2 programs better b, 0 better a, "
        "0 ties; exact sign test p = 0.5000"
    )


def test_compare_counts_wins_losses_and_ties():
    labelled, scores = scored({"c1": ("t1", 1, 2), "c2": ("t2", 1, 1), "c3": ("t2", 2, 1)})

    line = cp.compare(labelled, scores, "a", "b")

    assert line.startswith("+0.00 (95% over 2 tasks ")
    assert line.endswith("1 programs better b, 1 better a, 1 ties; exact sign test p = 1.0000")


# --- report, pairs, write_pairs --------------------------------------------


def test_report_prints_versions_comparisons_and_failed_undo_tests(monkeypatch, capsys):
    labelled = [{"task": "t1", "candidate": "c1"}, {"task": "t2", "candidate": "c2"}]
    level = {"original": 1, "rewritten": 1, "copy": 2}
    scores, steps = {}, {}
    for m in labelled:
        for arm in cp.ARMS:
            scores[(m["candidate"], arm)] = {"s1": level[arm], "s2": level[arm]}
            undo = {"kind": "undo", "status": "success" if arm == "copy" else "fail"}
            if arm != "copy":
                undo["failed"] = ["test_undo_add"]
            steps[(m["candidate"], arm, "s1")] = [undo]
    monkeypatch.setattr(cp, "load", lambda: (labelled, scores, steps))

    cp.report(None)
    out = capsys.readouterr().out

    assert "Programs with all three versions edited on every sequence: 2" in out
    assert "| original | 1.00 | 0 of 2 |" in out
    assert "| copy | 2.00 | 2 of 2 |" in out
    assert "1. Copy - original: +1.00" in out
    assert "2. Copy - rewritten: +1.00" in out
    assert "Rewritten - original (these programs): +0.00" in out
    assert "Most failed undo tests, original: [('test_undo_add', 2)]" in out
    assert "Most failed undo tests, copy: []" in out


def test_pairs_pairs_the_copy_version_with_the_original(monkeypatch):
    calls = []
    monkeypatch.setattr(cp, "load", lambda: ("L", "S", None))
    monkeypatch.setattr(cp, "write_pairs", lambda *a: calls.append(a))

    cp.pairs(Namespace(name="hist2_cow"))

    assert calls == [("hist2_cow", "copy", ("copy_on_write",), "L", "S")]


def fake_registry(monkeypatch, module):
    """Replace the config and task registry that write_pairs and prepare use
    with fakes; every task's prompt is "prompt for <task>"."""
    import harness.registry

    cfg = SimpleNamespace(
        tasks=None,
        writer=SimpleNamespace(prompt_template="template.txt"),
        execution=SimpleNamespace(sandbox_workers=1),
    )
    monkeypatch.setattr(module, "load_config", lambda path: cfg)
    monkeypatch.setattr(
        harness.registry,
        "load_tasks",
        lambda tasks: {"t": SimpleNamespace(writer_view=lambda: "t")},
    )
    monkeypatch.setattr(harness.registry, "load_template", lambda path: "T")
    monkeypatch.setattr(
        harness.registry, "build_writer_prompt", lambda view, t: f"prompt for {view}"
    )


def test_write_pairs_writes_the_editors_choice_and_the_rule(tmp_path, monkeypatch, capsys):
    means = {"c1": (0, 1, 2, 2), "c2": (1, 1, 1, 1), "c3": (2, 2, 0, 0)}  # original s1, s2; copy
    labelled, scores = [], {}
    for c, (o1, o2, n1, n2) in means.items():
        m = {"task": "t", "candidate": c * 8, "file": "shelf.py", "refactorings": ["private"]}
        labelled.append(m)
        scores[(m["candidate"], "original")] = {"s1": o1, "s2": o2}
        scores[(m["candidate"], "copy")] = {"s1": n1, "s2": n2}
        for arm in ("original", "copy"):
            f = tmp_path / "t" / m["candidate"][:12] / arm / "shelf.py"
            f.parent.mkdir(parents=True)
            f.write_text(f"# {c} {arm}\n")
    monkeypatch.setattr(cp, "OUT", tmp_path)
    monkeypatch.setattr(cp, "PAIRS", tmp_path)
    fake_registry(monkeypatch, cp)

    cp.write_pairs("cow", "copy", ("copy_on_write",), labelled, scores)

    rule = [json.loads(x) for x in (tmp_path / "cow_rule.jsonl").read_text().splitlines()]
    chosen = [json.loads(x) for x in (tmp_path / "cow.jsonl").read_text().splitlines()]
    assert [r["rule"] for r in rule] == ["copy_rewrite"] * 3
    assert all(r["chosen"].endswith("copy\n```\n") for r in rule)
    assert [r["rule"] for r in chosen] == ["counterfactual"] * 2  # the tie dropped
    first, last = chosen
    assert first["chosen"] == render_program({"shelf.py": b"# c1 copy\n"})
    assert first["chosen_id"] == hashlib.sha256(first["chosen"].encode()).hexdigest()
    assert first["rejected_id"] == "c1" * 8
    assert first["margin"] == "3/2" and first["chosen_scores"] == [[2], [2]]
    assert first["refactorings"] == ["private", "copy_on_write"]
    assert first["prompt"] == "prompt for t" and first["pairing_mode"] == "counterfactual"
    assert last["chosen_id"] == "c3" * 8 and last["margin"] == "2"
    assert "3 programs; ties 1; counterfactual pairs 2, 1 choosing the copy version" in (
        capsys.readouterr().out
    )


def test_prepare_keeps_copy_versions_that_pass_the_initial_checks(tmp_path, monkeypatch, capsys):
    import harness.sandbox.evaluator
    import harness.sandbox.runner

    class Evaluator:
        """Initial checks that fail only the program in bad.py."""

        def __init__(self, runner, workers=1):
            """Accept the runner and worker count like the real evaluator."""

        def check_initial(self, program, task):
            """Pass unless the program's file is bad.py."""
            return SimpleNamespace(passed="bad.py" not in program)

    programs = [
        {"task": "t", "candidate": c * 16, "file": f}
        for c, f in (("a", "good.py"), ("b", "gen.py"), ("c", "bad.py"))
    ]
    generator = PROGRAM + "\n    def each(self):\n        yield from self.items\n"
    for m, code in zip(programs, (PROGRAM, generator, PROGRAM), strict=True):
        f = tmp_path / "t" / m["candidate"][:12] / "rewritten" / m["file"]
        f.parent.mkdir(parents=True)
        f.write_text(code)
    (tmp_path / "manifest.json").write_text(json.dumps({"programs": programs}))
    monkeypatch.setattr(cp, "OUT", tmp_path)
    monkeypatch.setattr(cp, "MANIFEST", tmp_path / "copy_manifest.json")
    fake_registry(monkeypatch, cp)
    runner = SimpleNamespace(ensure_image=lambda: None)
    monkeypatch.setattr(harness.sandbox.runner, "make_runner", lambda cfg, owner: runner)
    monkeypatch.setattr(harness.sandbox.evaluator, "Evaluator", Evaluator)

    cp.prepare(None)

    made = (tmp_path / "t" / ("a" * 12) / "copy" / "good.py").read_text()
    assert made == cp.cow_variant(PROGRAM)
    data = json.loads((tmp_path / "copy_manifest.json").read_text())
    assert data == {"arms": list(cp.ARMS), "seed": cp.SEED, "programs": programs[:1]}
    out = capsys.readouterr().out
    assert "copy versions: 1 of 3" in out
    assert "'generators, async or scoping statements': 1" in out
    assert "'copy version fails the initial checks': 1" in out


# --- run and main ----------------------------------------------------------


def test_run_labels_the_copy_versions(monkeypatch):
    calls = []
    monkeypatch.setattr(cp, "label", lambda *a: calls.append(a))

    cp.run(Namespace(hours=1.5, store="s"))

    assert calls == [("copy", cp.MANIFEST, cp.TRIALS, 1.5, "s")]


def call_main(monkeypatch, argv):
    """Run main() with argv, every subcommand replaced by a recorder; return
    (subcommand name, parsed arguments)."""
    called = []
    for name in ("prepare", "run", "report", "pairs"):
        monkeypatch.setattr(cp, name, lambda args, name=name: called.append((name, args)))
    monkeypatch.setattr(sys, "argv", ["copy_counterfactual.py", *argv])
    cp.main()
    return called[0]


@pytest.mark.parametrize(
    ("argv", "name", "expected"),
    [
        (["prepare"], "prepare", {}),
        (["run"], "run", {"hours": 8.0, "store": "/home/pc/counterfactual/store"}),
        (["run", "--hours", "3", "--store", "/tmp/s"], "run", {"hours": 3.0, "store": "/tmp/s"}),
        (["pairs"], "pairs", {"name": "hist2_cow"}),
        (["pairs", "--name", "x"], "pairs", {"name": "x"}),
        (["report"], "report", {}),
    ],
)
def test_main_parses_each_subcommand(monkeypatch, argv, name, expected):
    called, args = call_main(monkeypatch, argv)

    assert called == name
    assert {k: getattr(args, k) for k in expected} == expected


def test_main_requires_a_subcommand(monkeypatch):
    with pytest.raises(SystemExit):
        call_main(monkeypatch, [])
