"""Unit tests for scripts/counterfactual_pairs.py (the refactoring rewrite,
trial scores, complete programs, pair rows and files, and the report).

All inputs are small synthetic programs, tmp_path files and fakes; nothing
touches the real store, sandbox or models.

Usage:
    uv run pytest tests/scripts/test_counterfactual_pairs.py
"""

import hashlib
import json
import sys
from argparse import Namespace
from fractions import Fraction
from types import SimpleNamespace

import counterfactual_pairs as cf
import pytest

from harness.models.parser import render_program

# A nested program with public state: add_twice calls the public add.
NESTED = """\
class Counter:
    def __init__(self):
        self.value = 0

    def add(self, amount):
        self.value += amount

    def add_twice(self, amount):
        self.add(amount)
        self.add(amount)
"""
# Not nested, state already private: no refactoring applies.
PRIVATE = """\
class Counter:
    def __init__(self):
        self._value = 0

    def add(self, amount):
        self._value += amount
"""
PUBLIC = PRIVATE.replace("_value", "value")


def counter(code):
    """Execute program text and return a new instance of its Counter class."""
    namespace = {}
    exec(compile(code, "<counter>", "exec"), namespace)
    return namespace["Counter"]()


# --- rewrite and features --------------------------------------------------


def test_rewrite_inlines_nested_calls_and_makes_the_state_private():
    text, done = cf.rewrite(NESTED)

    assert done == ["inline", "private"]
    assert "self.add(" not in text
    assert text.count("self._value += amount") == 3  # add, and add_twice twice


def test_rewrite_keeps_the_behaviour():
    before, after = counter(NESTED), counter(cf.rewrite(NESTED)[0])
    before.add_twice(3)
    after.add_twice(3)

    assert before.value == after._value == 6


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (NESTED.replace("self.value", "self._value"), ["inline"]),
        (PUBLIC, ["private"]),
        (PRIVATE, None),
    ],
    ids=["private nested", "public", "private"],
)
def test_rewrite_applies_only_the_refactorings_that_fit(code, expected):
    made = cf.rewrite(code)

    assert (made and made[1]) == expected


def test_rewrite_leaves_out_nested_programs_it_cannot_inline():
    nested_in_expression = PRIVATE.replace(
        "        self._value += amount\n",
        "        self._value += amount\n        return self._value\n\n"
        "    def add_twice(self, amount):\n        return self.add(amount) + self.add(amount)\n",
    )

    assert cf.rewrite(nested_in_expression) is None


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (NESTED, {"nested": True, "private": False, "copy": "plain"}),
        (PRIVATE, {"nested": False, "private": True, "copy": "plain"}),
        (
            "import copy\nclass Counter:\n    def __init__(self):\n        self._s = {}\n"
            "    def add(self):\n        s = copy.deepcopy(self._s)\n        self._s = s\n",
            {"nested": False, "private": True, "copy": "snapshot"},
        ),
        (
            "class Empty:\n    def __init__(self):\n        pass\n",
            {"nested": False, "private": None, "copy": "plain"},
        ),
    ],
    ids=["nested", "private", "snapshot", "no state"],
)
def test_features_describes_a_programs_design(code, expected):
    assert cf.features(code) == expected


# --- leading ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        (["success", "success", "success"], 3),
        (["success", "success", "fail", "success"], 2),
        (["fail", "success"], 0),
        ([], 0),
        ([None, "success"], 0),  # a step without a status stops the count
    ],
)
def test_leading_counts_successes_before_the_first_failure(statuses, expected):
    steps = [{} if s is None else {"status": s} for s in statuses]

    assert cf.leading(steps) == expected


# --- load_scores and complete ----------------------------------------------


def trial(candidate, arm, sequence, score, steps=()):
    """One trials.jsonl row."""
    return {
        "task": "t",
        "candidate": candidate,
        "arm": arm,
        "sequence": sequence,
        "score": score,
        "steps": list(steps),
    }


def write_run(folder, programs, rows):
    """Write manifest.json (the programs) and trials.jsonl (the rows) to folder."""
    (folder / "manifest.json").write_text(json.dumps({"programs": programs}))
    (folder / "trials.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_load_scores_indexes_scores_and_steps(tmp_path, monkeypatch):
    step = {"kind": "undo", "status": "success"}
    programs = [{"task": "t", "candidate": "c1"}]
    write_run(
        tmp_path,
        programs,
        [trial("c1", "original", "s1", 2, [step]), trial("c1", "rewritten", "s1", 0)],
    )
    monkeypatch.setattr(cf, "OUT", tmp_path)

    loaded, scores, steps = cf.load_scores()

    assert loaded == programs
    assert scores[("c1", "original")] == {"s1": 2}
    assert scores[("c1", "rewritten")] == {"s1": 0}
    assert steps[("c1", "original", "s1")] == [step]


def test_complete_keeps_programs_with_both_versions_on_the_same_sequences():
    programs = [{"candidate": c} for c in ("full", "one arm", "other seqs", "one seq")]
    both = {"s1": 1, "s2": 0}
    scores = {
        ("full", "original"): both,
        ("full", "rewritten"): both,
        ("one arm", "original"): both,
        ("other seqs", "original"): both,
        ("other seqs", "rewritten"): {"s1": 1, "s3": 0},
        ("one seq", "original"): {"s1": 1},
        ("one seq", "rewritten"): {"s1": 1},
    }

    assert cf.complete(programs, scores) == programs[:1]


# --- pair_row --------------------------------------------------------------


def test_pair_row_adds_both_sides_and_the_margin_to_the_base():
    base = {"task_id": "t", "prompt": "p"}
    chosen = {"text": "A", "id": "a", "scores": [[2], [2]], "mean": Fraction(2)}
    rejected = {"text": "B", "id": "b", "scores": [[0], [1]], "mean": Fraction(1, 2)}

    row = cf.pair_row(base, chosen, rejected, "counterfactual")

    assert row == {
        "task_id": "t",
        "prompt": "p",
        "chosen": "A",
        "rejected": "B",
        "chosen_id": "a",
        "rejected_id": "b",
        "rule": "counterfactual",
        "chosen_scores": [[2], [2]],
        "rejected_scores": [[0], [1]],
        "margin": "3/2",
    }
    assert base == {"task_id": "t", "prompt": "p"}  # not changed in place


# --- pairs -----------------------------------------------------------------


def fake_registry(monkeypatch):
    """Replace the config and task registry that pairs uses with fakes; every
    task's prompt is "prompt for <task>"."""
    import harness.registry

    cfg = SimpleNamespace(tasks=None, writer=SimpleNamespace(prompt_template="template.txt"))
    monkeypatch.setattr(cf, "load_config", lambda path: cfg)
    monkeypatch.setattr(
        harness.registry,
        "load_tasks",
        lambda tasks: {"t": SimpleNamespace(writer_view=lambda: "t")},
    )
    monkeypatch.setattr(harness.registry, "load_template", lambda path: "T")
    monkeypatch.setattr(
        harness.registry, "build_writer_prompt", lambda view, t: f"prompt for {view}"
    )


def test_pairs_writes_the_editors_choice_and_the_rule(tmp_path, monkeypatch, capsys):
    # candidate -> (original s1, s2; rewritten s1, s2); "d" has one sequence only
    runs = {"a": (0, 1, 2, 2), "b": (1, 1, 1, 1), "c": (2, 2, 0, 0)}
    programs, rows = [], []
    for c, (o1, o2, r1, r2) in runs.items():
        programs.append(
            {"task": "t", "candidate": c * 16, "file": "f.py", "refactorings": ["inline"]}
        )
        rows += [
            trial(c * 16, "original", "s1", o1),
            trial(c * 16, "original", "s2", o2),
            trial(c * 16, "rewritten", "s1", r1),
            trial(c * 16, "rewritten", "s2", r2),
        ]
    programs.append({"task": "t", "candidate": "d" * 16, "file": "f.py", "refactorings": []})
    rows += [trial("d" * 16, "original", "s1", 1), trial("d" * 16, "rewritten", "s1", 0)]
    for m in programs:
        for arm in cf.ARMS:
            f = tmp_path / "t" / m["candidate"][:12] / arm / "f.py"
            f.parent.mkdir(parents=True)
            f.write_text(f"# {m['candidate'][0]} {arm}\n")
    write_run(tmp_path, programs, rows)
    monkeypatch.setattr(cf, "OUT", tmp_path)
    monkeypatch.setattr(cf, "PAIRS", tmp_path)
    fake_registry(monkeypatch)

    cf.pairs(Namespace(name="cf"))

    rule = [json.loads(x) for x in (tmp_path / "cf_rule.jsonl").read_text().splitlines()]
    chosen = [json.loads(x) for x in (tmp_path / "cf.jsonl").read_text().splitlines()]
    assert [r["rule"] for r in rule] == ["rewrite"] * 3  # "d" is not complete
    assert [r["margin"] for r in chosen] == ["3/2", "2"]  # the tie "b" gives no pair
    first, last = chosen
    assert first["chosen"] == render_program({"f.py": b"# a rewritten\n"})
    assert last["chosen"] == render_program({"f.py": b"# c original\n"})
    assert first["chosen_id"] == hashlib.sha256(first["chosen"].encode()).hexdigest()
    assert first["rejected_id"] == "a" * 16
    assert first["refactorings"] == ["inline"]
    assert first["prompt"] == "prompt for t" and first["strict_subset"] is False
    assert "3 programs labelled; ties 1; counterfactual pairs 2, 1 choosing the rewritten" in (
        capsys.readouterr().out
    )


# --- report ----------------------------------------------------------------


def test_report_prints_the_tables_and_the_tests(tmp_path, monkeypatch, capsys):
    # candidate -> (task, refactoring, original score, rewritten score) on s1 and s2
    runs = {
        "c1": ("t1", "inline", 1, 2),
        "c2": ("t2", "private", 1, 1),
        "c3": ("t2", "private", 2, 1),
    }
    programs, rows = [], []
    for c, (task, refactoring, o, r) in runs.items():
        programs.append({"task": task, "candidate": c, "refactorings": [refactoring]})
        for s in ("s1", "s2"):
            undo = c == "c1" and s == "s1"
            rows.append(trial(c, "original", s, o, [{"kind": "undo", "status": "fail"}] * undo))
            rows.append(trial(c, "rewritten", s, r, [{"kind": "undo", "status": "success"}] * undo))
    write_run(tmp_path, programs, rows)
    monkeypatch.setattr(cf, "OUT", tmp_path)

    cf.report(None)
    out = capsys.readouterr().out

    assert "Programs with both versions edited on every sequence: 3" in out
    assert "| 3 | all | 1.33 | 1.33 | 1 | 1 | 1 |" in out
    assert "| 1 | inline | 1.00 | 2.00 | 1 | 0 | 0 |" in out
    assert "| 2 | private | 1.50 | 1.00 | 0 | 1 | 1 |" in out
    assert "per sequence: +0.00 (95% over 2 tasks" in out
    assert "1 programs better rewritten, 1 better original; exact sign test p = 1.0000" in out
    assert "Undo works when reached, original: 0 of 1" in out
    assert "Undo works when reached, rewritten: 1 of 1" in out
    assert "Per task (rewritten - original): {'t1': '+1.00 (1)', 't2': '-0.50 (2)'}" in out


def test_report_stops_after_the_count_without_complete_programs(tmp_path, monkeypatch, capsys):
    write_run(tmp_path, [{"task": "t", "candidate": "c1"}], [trial("c1", "original", "s1", 1)])
    monkeypatch.setattr(cf, "OUT", tmp_path)

    cf.report(None)

    assert capsys.readouterr().out == "Programs with both versions edited on every sequence: 0\n"


# --- prepare ---------------------------------------------------------------


def test_prepare_draws_rewrites_and_checks_the_pool(tmp_path, monkeypatch, capsys):
    import harness.registry
    import harness.sandbox.evaluator
    import harness.sandbox.runner

    class Evaluator:
        """Initial checks that fail only the program in bad.py."""

        def __init__(self, runner, workers=1):
            """Accept the runner and worker count like the real evaluator."""

        def check_initial(self, program, task):
            """Pass unless the program's file is bad.py."""
            return SimpleNamespace(passed="bad.py" not in program)

    def candidate(cid, passed=True, samples=(0,)):
        """A task record's candidate."""
        return SimpleNamespace(candidate_id=cid, initially_passed=passed, sample_indices=samples)

    def record(task, *candidates):
        """A task record with its candidates."""
        return SimpleNamespace(task_id=task, candidates=list(candidates))

    collections = {
        # samples alternate the hints "" (allowed) and "worked example" (not allowed)
        "hints.yaml": [
            record("t", candidate("p1"), candidate("p2", samples=(1,)), candidate("p3", False))
        ],
        "all.yaml": [
            record("t", candidate("p1"), candidate("p4"), candidate("p5")),
            record("u", candidate("p6")),
        ],
    }
    blobs = {
        "p1": {"t.py": NESTED.encode()},
        "p2": {"t.py": PUBLIC.encode()},
        "p3": {"t.py": PUBLIC.encode()},
        "p4": {"t.py": PRIVATE.encode()},
        "p5": {"bad.py": PUBLIC.encode()},
        "p6": {"u.py": PUBLIC.encode()},
    }
    hints = {"hints.yaml": ("", "worked example"), "all.yaml": ()}

    def load_config(path):
        """A config whose writer has the path's design hints."""
        return SimpleNamespace(
            path=path.name,
            tasks=None,
            writer=SimpleNamespace(design_hints=hints.get(path.name, ())),
            execution=SimpleNamespace(sandbox_workers=1),
        )

    monkeypatch.setattr(cf, "POOL", {"hints.yaml": {""}, "all.yaml": None})
    monkeypatch.setattr(cf, "OUT", tmp_path)
    monkeypatch.setattr(cf, "load_config", load_config)
    monkeypatch.setattr(cf, "load_records", lambda cfg: (collections[cfg.path], blobs))
    monkeypatch.setattr(harness.registry, "load_tasks", lambda tasks: {"t": None, "u": None})
    runner = SimpleNamespace(ensure_image=lambda: None)
    monkeypatch.setattr(harness.sandbox.runner, "make_runner", lambda cfg, owner: runner)
    monkeypatch.setattr(harness.sandbox.evaluator, "Evaluator", Evaluator)

    cf.prepare(Namespace(cap=6))

    data = json.loads((tmp_path / "manifest.json").read_text())
    assert (data["arms"], data["seed"], data["cap"]) == (list(cf.ARMS), cf.SEED, 6)
    assert [(m["task"], m["candidate"], m["config"]) for m in data["programs"]] == [
        ("t", "p1", "hints.yaml"),
        ("u", "p6", "all.yaml"),
    ]
    assert data["programs"][0]["refactorings"] == ["inline", "private"]
    assert data["programs"][0]["original"]["nested"] is True
    assert data["programs"][0]["rewritten"]["nested"] is False
    assert (tmp_path / "t" / "p1" / "original" / "t.py").read_text() == NESTED
    assert (tmp_path / "t" / "p1" / "rewritten" / "t.py").read_text() == cf.rewrite(NESTED)[0]
    out = capsys.readouterr().out
    assert "pool: 4 passing programs on 2 tasks" in out
    assert "'no refactoring applies': 1" in out
    assert "'rewritten version fails the initial checks': 1" in out


# --- main ------------------------------------------------------------------


def call_main(monkeypatch, argv):
    """Run main() with argv, every subcommand replaced by a recorder; return
    (subcommand name, parsed arguments)."""
    called = []
    for name in ("prepare", "run", "pairs", "report"):
        monkeypatch.setattr(cf, name, lambda args, name=name: called.append((name, args)))
    monkeypatch.setattr(sys, "argv", ["counterfactual_pairs.py", *argv])
    cf.main()
    return called[0]


@pytest.mark.parametrize(
    ("argv", "name", "expected"),
    [
        (["prepare"], "prepare", {"cap": cf.CAP}),
        (["prepare", "--cap", "2"], "prepare", {"cap": 2}),
        (["run"], "run", {"hours": 10.0, "store": "/home/pc/counterfactual/store"}),
        (["run", "--hours", "1", "--store", "/tmp/s"], "run", {"hours": 1.0, "store": "/tmp/s"}),
        (["pairs"], "pairs", {"name": "hist2_cf"}),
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
