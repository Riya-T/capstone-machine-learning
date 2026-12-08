"""Unit tests for scripts/state_container_observe.py (trial rows from faked
collections, the undo string, the bootstrap, within-cell differences and each
printed part), on synthetic rows and a temporary counterfactual folder.

Usage:
    uv run pytest tests/scripts/test_state_container_observe.py
"""

import json
from types import SimpleNamespace as NS

import pytest
import state_container_observe as sco

ONE_PRIVATE = (
    "class A:\n    def __init__(self):\n        self._items = []\n\n"
    "    def add(self, x):\n        self._items.append(x)\n"
)
TWO_PUBLIC_NESTED = (
    "class B:\n    def __init__(self):\n        self.items = []\n        self.count = 0\n\n"
    "    def add(self, x):\n        self.items.append(x)\n        self.count += 1\n\n"
    "    def add_two(self, x):\n        self.add(x)\n        self.add(x)\n"
)


def row(w="_w", task="t1", n=1, nest=False, priv=True, undo=None, score=0):
    """One eval trial row as eval_rows returns it."""
    return dict(w=w, task=task, n=n, nest=nest, priv=priv, undo=undo, score=score)


def test_undo_str_counts_trials_that_reached_undo():
    sel = [row(undo=True), row(undo=False), row(undo=True), row(undo=None)]
    assert sco.undo_str(sel) == "2 of 3 (67%)"


def test_undo_str_is_a_dash_when_no_trial_reached_undo():
    assert sco.undo_str([row(undo=None)]) == "-"


def test_boot_of_equal_differences_has_a_zero_width_interval():
    assert sco.boot([0.5, 0.5, 0.5], n=200) == (0.5, 0.5, 0.5)


def test_boot_is_reproducible_and_brackets_the_mean():
    diffs = [0.0, 1.0, 2.0, 5.0]
    d, lo, hi = sco.boot(diffs, n=500, seed=3)
    assert sco.boot(diffs, n=500, seed=3) == (d, lo, hi)
    assert lo <= d <= hi and d == 2.0


def test_within_compares_one_against_several_attributes_in_each_cell():
    rows = [row(n=1, score=1), row(n=1, score=3), row(n=2, score=0), row(n=3, score=2)]
    assert sco.within(rows, lambda r: r["score"]) == "+1.00 (+1.00 to +1.00), 1 cells"


def test_within_leaves_out_values_that_are_none_and_cells_with_one_side():
    rows = [row(n=1, undo=True), row(n=2, undo=None), row(task="t2", n=1, undo=True)]
    assert sco.within(rows, lambda r: r["undo"]) == "no cells with both"


@pytest.fixture
def fake_store(monkeypatch, tmp_path):
    """One existing eval config (_w) whose single task has three candidates."""
    (tmp_path / "eval_w.yaml").write_text("x")
    monkeypatch.setattr(sco, "CONFIG", str(tmp_path / "eval{}.yaml"))
    monkeypatch.setattr(sco, "load_config", lambda path: NS(tasks="tasks"))
    steps = [NS(change=NS(kind=k)) for k in ("add", "undo", "add")]
    monkeypatch.setattr(sco, "load_tasks", lambda t: {"t1": NS(sequence=lambda s: NS(steps=steps))})
    cands = [
        NS(candidate_id="a", initially_passed=True, trials={("s1", 0): {1: "success"}}),
        NS(candidate_id="b", initially_passed=True, trials={("s1", 0): {1: "success", 2: "error"}}),
        NS(candidate_id="c", initially_passed=False, trials={("s1", 0): {1: "success"}}),
    ]
    programs = {"a": {"m.py": ONE_PRIVATE.encode()}, "b": {"m.py": TWO_PUBLIC_NESTED.encode()}}
    programs["c"] = programs["a"]
    record = NS(task_id="t1", candidates=cands)
    monkeypatch.setattr(sco, "load_records", lambda cfg: ([record], programs))


def test_eval_rows_skips_writers_without_a_config(fake_store):
    assert sco.eval_rows(["_missing"]) == []


def test_eval_rows_describe_each_passing_programs_trials(fake_store):
    assert sco.eval_rows(["_w"]) == [
        row(n=1, nest=False, priv=True, undo=None, score=1),
        row(n=2, nest=True, priv=False, undo=False, score=1),
    ]


def test_eval_table_prints_not_nested_cells_by_privacy_and_attribute_count(capsys):
    every = {"g": [row(n=1, undo=True, score=2), row(n=2, priv=False), row(nest=True)]}
    sco.eval_table(every)
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "## 1. Eval tasks, not-nested programs"
    assert lines[4:] == [
        "| g | all private | one | 1 | 1 of 1 (100%) | 2.00 |",
        "| g | some public | several | 1 | - | 0.00 |",
    ]


def test_within_lines_compare_trained_writers_and_all_writers(capsys):
    every = {g: [] for g in ("base", "D", "other trained", "found")}
    every["base"] = [row(n=1, score=2), row(n=2, score=1)]
    sco.within_lines(every)
    lines = capsys.readouterr().out.splitlines()
    assert lines[2:4] == ["  undo: no cells with both", "  score: no cells with both"]
    assert lines[-1] == "  score: +1.00 (+1.00 to +1.00), 1 cells"


def test_attribute_shares_prints_each_groups_one_attribute_share(capsys):
    sco.attribute_shares({"g": [row(n=1), row(n=2), row(n=1), row(n=1)]})
    assert capsys.readouterr().out.splitlines()[2:] == ["  g: 75% of 4"]


def test_share_correlations_over_writers(capsys):
    # writer _a: shares 1 and mean score 3; writer _b: shares 0 and mean score 1
    every = {"g": [row("_a", n=1, score=3), row("_b", n=2, nest=True, priv=False, score=1)]}
    sco.share_correlations(every)
    assert capsys.readouterr().out.splitlines() == [
        "2 writers, share 'not nested, private' vs mean score: correlation 1.00",
        "2 writers, share 'not nested, private, one attribute' vs mean score: correlation 1.00",
        "2 writers, share 'not nested, one attribute' vs mean score: correlation 1.00",
    ]


def test_train_table_reads_versions_and_trials_from_the_folder(tmp_path, capsys):
    programs = [{"task": "t1", "candidate": "cand0123456789", "file": "m.py"}]
    for arm, code in (("original", TWO_PUBLIC_NESTED), ("rewritten", ONE_PRIVATE)):
        folder = tmp_path / "t1" / "cand01234567" / arm
        folder.mkdir(parents=True)
        (folder / "m.py").write_text(code)
    (tmp_path / "manifest.json").write_text(json.dumps({"programs": programs}))
    undo_ok = [{"kind": "add", "status": "success"}, {"kind": "undo", "status": "success"}]
    trials = [
        {"candidate": "cand0123456789", "arm": "original", "steps": [], "score": 0},
        {"candidate": "cand0123456789", "arm": "rewritten", "steps": undo_ok, "score": 2},
    ]
    (tmp_path / "trials.jsonl").write_text("\n".join(json.dumps(t) for t in trials))
    sco.train_table(tmp_path)
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == "## 2. Train tasks, counterfactual labelling trials"
    assert lines[5:] == [
        "| original | several | 1 | 0 of 0 | 0.00 |",
        "| rewritten | one | 1 | 1 of 1 | 2.00 |",
        "Rewritten programs with one state attribute: 1 of 1",
    ]


def test_main_runs_every_group_through_each_part_in_order(monkeypatch):
    calls = []
    monkeypatch.setattr(sco, "GROUPS", {"g": ["_a"], "h": ["_b"]})
    monkeypatch.setattr(sco, "eval_rows", lambda suffixes: [row(suffixes[0])])
    for name in ("eval_table", "within_lines", "attribute_shares", "share_correlations"):
        monkeypatch.setattr(sco, name, lambda every, name=name: calls.append((name, every)))
    monkeypatch.setattr(sco, "train_table", lambda: calls.append(("train_table", None)))
    sco.main()
    every = {"g": [row("_a")], "h": [row("_b")]}
    assert calls == [
        ("eval_table", every),
        ("within_lines", every),
        ("attribute_shares", every),
        ("share_correlations", every),
        ("train_table", None),
    ]
