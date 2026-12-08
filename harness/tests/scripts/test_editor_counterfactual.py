"""Unit tests for scripts/editor_counterfactual.py (program selection, reading
Phi-4's trials, the version table, the report, the command line and the
resumable `run` loop), with the editor, sandbox, store and files faked.

Usage:
    uv run pytest tests/scripts/test_editor_counterfactual.py
"""

import json
import sys
from types import SimpleNamespace as NS

import editor_counterfactual as ec
import pytest

import harness.collection.editor
import harness.models.backends
import harness.registry
import harness.sandbox.evaluator
import harness.sandbox.runner
import harness.store

CAND = "c" * 16


def trial_line(candidate, arm, sequence, score=1, steps=()):
    """One line of Phi-4's trials file."""
    row = {"candidate": candidate, "arm": arm, "sequence": sequence}
    return json.dumps(row | {"score": score, "steps": list(steps)})


def test_programs_are_the_four_version_programs_of_the_14b_labels(monkeypatch):
    calls = []
    monkeypatch.setattr(ec, "load", lambda *a: calls.append(a) or (["program"], {}, {}))
    assert ec.programs() == ["program"]
    assert calls == [(ec.ARMS4, ec.MANIFEST, (ec.COPY_TRIALS, ec.TRIALS))]


@pytest.fixture
def fourteen_b(monkeypatch):
    """Three programs, each edited by the 14B on sequences s1 and s2."""
    progs = [{"task": "t", "candidate": c} for c in ("a", "b", "d")]
    scores14 = {(c, "original"): {"s1": 1, "s2": 2} for c in "abd"}
    monkeypatch.setattr(ec, "programs", lambda: progs)
    monkeypatch.setattr(ec, "load", lambda *a: (progs, scores14, {}))
    return progs


def test_load_phi4_keeps_programs_with_every_version_on_the_14bs_sequences(
    monkeypatch, tmp_path, fourteen_b
):
    lines = [trial_line("a", arm, s) for arm in ec.ARMS for s in ("s1", "s2")]
    lines += [trial_line("b", arm, s) for arm in ("original", "copy") for s in ("s1", "s2")]
    lines += [trial_line("d", arm, "s1") for arm in ec.ARMS]  # one sequence short
    (tmp_path / "phi4.jsonl").write_text("\n".join(lines))
    monkeypatch.setattr(ec, "PHI4_TRIALS", tmp_path / "phi4.jsonl")
    labelled, _, _ = ec.load_phi4()
    assert labelled == [fourteen_b[0]]


def test_load_phi4_reads_scores_and_steps_by_version_and_sequence(
    monkeypatch, tmp_path, fourteen_b
):
    steps = [{"kind": "undo", "status": "success"}]
    (tmp_path / "phi4.jsonl").write_text(trial_line("a", "copy", "s2", score=3, steps=steps))
    monkeypatch.setattr(ec, "PHI4_TRIALS", tmp_path / "phi4.jsonl")
    _, scores, step_map = ec.load_phi4()
    assert scores[("a", "copy")] == {"s2": 3}
    assert step_map == {("a", "copy", "s2"): steps}


def test_load_phi4_without_a_trials_file_labels_nothing(monkeypatch, tmp_path, fourteen_b):
    monkeypatch.setattr(ec, "PHI4_TRIALS", tmp_path / "missing.jsonl")
    assert ec.load_phi4() == ([], {}, {})


def test_table_prints_mean_score_and_undo_per_version(capsys):
    labelled = [{"task": "t1", "candidate": "a"}, {"task": "t2", "candidate": "b"}]
    scores = {
        ("a", "original"): {"s1": 1, "s2": 3},
        ("b", "original"): {"s1": 4},
        ("a", "copy"): {"s1": 0},
        ("b", "copy"): {"s1": 1},
        ("a", "commit"): {"s1": 2},
        ("b", "commit"): {"s1": 2},
    }
    undo_ok = [{"kind": "undo", "status": "success"}]
    steps = {
        ("a", "original", "s1"): [
            {"kind": "add", "status": "success"},
            {"kind": "undo", "status": "failure"},
        ],
        ("a", "copy", "s1"): undo_ok,
        ("b", "copy", "s1"): undo_ok,
        ("other", "copy", "s1"): undo_ok,  # not a labelled program
    }
    ec.table(labelled, scores, steps)
    assert capsys.readouterr().out.splitlines() == [
        "| Version | Mean changes before the first failure | Undo works, when reached |",
        "|---|---:|---:|",
        "| original | 3.00 | 0 of 1 |",
        "| copy | 0.50 | 2 of 2 |",
        "| commit | 2.00 | 0 of 0 |",
    ]


def test_report_compares_phi4_then_the_14b_and_reads_phi4s_answer_store(monkeypatch, capsys):
    labelled = [{"task": "t", "candidate": "a"}]
    monkeypatch.setattr(ec, "load_phi4", lambda: (labelled, {"who": "phi4"}, {}))
    monkeypatch.setattr(ec, "load", lambda *a: (labelled, {"who": "14b"}, {}))
    monkeypatch.setattr(ec, "table", lambda labelled, scores, steps: print("TABLE", scores["who"]))
    monkeypatch.setattr(ec, "compare", lambda lab, scores, a, b: f"{scores['who']} {b}-{a}")
    stores = []
    monkeypatch.setattr(ec.cc, "STORE", "/14b/store")
    monkeypatch.setattr(ec.cc, "save_table", lambda: stores.append(ec.cc.STORE))
    ec.report(None)
    out = [line for line in capsys.readouterr().out.splitlines() if line]
    assert out == [
        "Phi-4: programs with all three versions edited on every sequence: 1",
        "TABLE phi4",
        "Q1. Commit - copy (primary): phi4 commit-copy",
        "Q2. Copy - original: phi4 copy-original",
        "Q3. Commit - original: phi4 commit-original",
        "The 14B editor on the same programs:",
        "TABLE 14b",
        "14B commit - copy: 14b commit-copy",
        "14B commit - original: 14b commit-original",
    ]
    assert stores == [ec.PHI4_STORE]


@pytest.fixture
def commands(monkeypatch):
    """Record the subcommand main dispatches to and the arguments it parsed."""
    calls = []
    monkeypatch.setattr(ec, "run", lambda args: calls.append(("run", args)))
    monkeypatch.setattr(ec, "report", lambda args: calls.append(("report", args)))
    return calls


def test_main_run_defaults_to_14_hours_and_phi4s_store(monkeypatch, commands):
    monkeypatch.setattr(sys, "argv", ["editor_counterfactual.py", "run"])
    ec.main()
    ((name, args),) = commands
    assert (name, args.hours, args.store) == ("run", 14.0, ec.PHI4_STORE)


def test_main_run_takes_hours_and_store(monkeypatch, commands):
    monkeypatch.setattr(sys, "argv", ["x", "run", "--hours", "2.5", "--store", "/s"])
    ec.main()
    assert (commands[0][1].hours, commands[0][1].store) == (2.5, "/s")


def test_main_report_dispatches_to_report(monkeypatch, commands):
    monkeypatch.setattr(sys, "argv", ["x", "report"])
    ec.main()
    assert [name for name, _ in commands] == ["report"]


def test_main_requires_a_subcommand(monkeypatch, commands):
    monkeypatch.setattr(sys, "argv", ["x"])
    with pytest.raises(SystemExit):
        ec.main()
    assert commands == []


class FakeStore:
    """Stands in for harness.store.Store as a context manager."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def config(seed=7, max_sequences=2):
    """A minimal editor config."""
    return NS(
        seed=seed,
        tasks=NS(max_sequences=max_sequences),
        execution=NS(sandbox_workers=1),
        editor=NS(backend=NS(model="phi4")),
    )


@pytest.fixture
def run_env(monkeypatch, tmp_path):
    """Fake every model, sandbox and store call of run(): one program, three
    sequences of which the configs keep two, each trial passing its first step."""
    monkeypatch.setattr(ec, "load_config", lambda path: config())
    steps = [NS(change=NS(kind="add")), NS(change=NS(kind="undo"))]
    seqs = [NS(id=f"s{i}", steps=steps) for i in (1, 2, 3)]
    tasks = {"t1": NS(id="t1", sequences=seqs)}
    monkeypatch.setattr(harness.registry, "load_tasks", lambda cfg_tasks: tasks)
    runner = NS(ensure_image=lambda: None)
    monkeypatch.setattr(harness.sandbox.runner, "make_runner", lambda cfg, owner: runner)
    monkeypatch.setattr(harness.sandbox.evaluator, "Evaluator", lambda runner, workers: "ev")
    monkeypatch.setattr(harness.collection.editor, "Editor", lambda cfg, evaluator: "editor")
    monkeypatch.setattr(harness.store, "Store", FakeStore)
    seeds, trials = [], []
    monkeypatch.setattr(
        harness.models.backends, "make_backend", lambda cfg, seed: seeds.append(seed) or seed
    )
    monkeypatch.setattr(harness.models.backends, "CachedBackend", lambda inner, store: inner)

    def run_trial(editor, evaluator, backend, program, seq):
        trials.append((program, seq.id))
        return [{"status": "success"}, {"status": "failure"}]

    monkeypatch.setattr(ec, "run_trial", run_trial)
    monkeypatch.setattr(ec, "programs", lambda: [{"task": "t1", "candidate": CAND, "file": "m.py"}])
    monkeypatch.setattr(ec, "OUT", tmp_path)
    for arm in ec.ARMS:
        (tmp_path / "t1" / CAND[:12] / arm).mkdir(parents=True)
        (tmp_path / "t1" / CAND[:12] / arm / "m.py").write_bytes(arm.encode())
    out = tmp_path / "phi4_trials.jsonl"
    monkeypatch.setattr(ec, "PHI4_TRIALS", out)
    return NS(seeds=seeds, trials=trials, out=out, args=NS(hours=1.0, store=str(tmp_path)))


@pytest.mark.parametrize("other", [config(seed=8), config(max_sequences=3)])
def test_run_refuses_a_config_that_changes_the_14bs_seed_or_sequences(monkeypatch, run_env, other):
    monkeypatch.setattr(ec, "load_config", lambda p: config() if str(p) == ec.CONFIG else other)
    with pytest.raises(SystemExit, match="must keep the 14B's seed and sequences"):
        ec.run(run_env.args)
    assert run_env.trials == []


def test_run_skips_trials_already_written_and_appends_the_rest(run_env, capsys):
    run_env.out.write_text(trial_line(CAND, "original", "s1") + "\n")
    ec.run(run_env.args)
    assert run_env.trials == [
        ({"m.py": b"original"}, "s2"),
        ({"m.py": b"copy"}, "s1"),
        ({"m.py": b"copy"}, "s2"),
        ({"m.py": b"commit"}, "s1"),
        ({"m.py": b"commit"}, "s2"),
    ]
    assert len(run_env.out.read_text().splitlines()) == 6
    capsys.readouterr()


def test_run_writes_tagged_steps_and_the_leading_score(run_env, capsys):
    ec.run(run_env.args)
    row = json.loads(run_env.out.read_text().splitlines()[0])
    assert row == {
        "task": "t1",
        "candidate": CAND,
        "arm": "original",
        "sequence": "s1",
        "editor": "phi4",
        "steps": [{"status": "success", "kind": "add"}, {"status": "failure", "kind": "undo"}],
        "score": 1,
    }
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "editor phi4, 1 programs"
    assert lines[1] == f"t1 {CAND[:12]} original s1: score 1 success failure"


def test_run_uses_the_14bs_seed_for_each_sequence(run_env, capsys):
    ec.run(run_env.args)
    expected = [
        harness.models.backends.derive_seed(7, "t1", CAND, s, 0, "counterfactual")
        for _ in ec.ARMS
        for s in ("s1", "s2")
    ]
    assert run_env.seeds == expected
    capsys.readouterr()


def test_run_stops_when_the_time_budget_is_spent(run_env, capsys):
    run_env.args.hours = -1.0
    ec.run(run_env.args)
    assert run_env.trials == []
    assert capsys.readouterr().out.splitlines()[-1] == "time budget reached"
