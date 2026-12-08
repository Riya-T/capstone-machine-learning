"""Unit tests for scripts/train_undo_by_hint.py (the plain-prompt test, trial
outcomes, row collection from faked collections and the three printed tables).

Usage:
    uv run pytest tests/scripts/test_train_undo_by_hint.py
"""

from types import SimpleNamespace as NS

import train_undo_by_hint as tu

PRIVATE = (
    "class A:\n    def __init__(self):\n        self._items = []\n\n"
    "    def add(self, x):\n        self._items.append(x)\n"
)
NESTED_PUBLIC = (
    "class B:\n    def __init__(self):\n        self.items = []\n\n"
    "    def add(self, x):\n        self.items.append(x)\n\n"
    "    def add_two(self, x):\n        self.add(x)\n        self.add(x)\n"
)
NO_STATE = "class C:\n    def __init__(self):\n        pass\n"


def sequence(*kinds):
    """A task sequence whose steps have the given change kinds."""
    return NS(steps=[NS(change=NS(kind=k)) for k in kinds])


def row(task="t1", plain=True, nest=False, priv=True, undo=None, score=0):
    """One collected trial row."""
    return dict(cfg="c", task=task, plain=plain, nest=nest, priv=priv, undo=undo, score=score)


def test_is_plain_when_a_sample_got_the_empty_hint():
    assert tu.is_plain([1, 2], ("", "copy example"))  # index 2 cycles to hint 0


def test_is_not_plain_when_every_sample_got_the_example():
    assert not tu.is_plain([1, 3], ("", "copy example"))


def test_trial_outcome_counts_changes_and_marks_undo_not_reached():
    seq = sequence("add", "add", "add")
    assert tu.trial_outcome(seq, {1: "success", 2: "success", 3: "success"}) == (None, 3)


def test_trial_outcome_records_a_working_undo():
    seq = sequence("add", "undo", "add")
    assert tu.trial_outcome(seq, {1: "success", 2: "success", 3: "failure"}) == (True, 2)


def test_trial_outcome_stops_at_a_failed_undo():
    seq = sequence("add", "undo", "add")
    assert tu.trial_outcome(seq, {1: "success", 2: "failure", 3: "success"}) == (False, 1)


def test_trial_outcome_stops_where_the_trial_has_no_status():
    seq = sequence("add", "add", "undo")
    assert tu.trial_outcome(seq, {1: "success"}) == (None, 1)


def candidate(cid, passed=True, trials=None, samples=(0,)):
    """One synthetic collection candidate."""
    if trials is None:
        trials = {("s1", 0): {1: "success", 2: "success"}}
    return NS(candidate_id=cid, initially_passed=passed, trials=trials, sample_indices=samples)


def fake_collection(monkeypatch, candidates, programs, hints=("", "copy example")):
    """Replace config, task and store loading with one synthetic task."""
    cfg = NS(writer=NS(design_hints=hints), tasks="tasks")
    monkeypatch.setattr(tu, "load_config", lambda path: cfg)
    task = NS(sequence=lambda seq_id: sequence("add", "undo"))
    monkeypatch.setattr(tu, "load_tasks", lambda tasks: {"t1": task})
    record = NS(task_id="t1", candidates=candidates)
    monkeypatch.setattr(tu, "load_records", lambda cfg: ([record], programs))


def test_collect_rows_skips_failing_programs_and_programs_without_trials(monkeypatch):
    cands = [candidate("a"), candidate("b", passed=False), candidate("c", trials={})]
    programs = {k: {"m.py": PRIVATE.encode()} for k in "abc"}
    fake_collection(monkeypatch, cands, programs)
    rows = tu.collect_rows(["../configs/x_hints2.yaml"])
    assert rows == [
        dict(cfg="x_hints2", task="t1", plain=True, nest=False, priv=True, undo=True, score=2)
    ]


def test_collect_rows_marks_nesting_and_treats_no_state_as_not_private(monkeypatch):
    cands = [candidate("n", samples=(1,)), candidate("e", samples=(1,))]
    programs = {"n": {"m.py": NESTED_PUBLIC.encode()}, "e": {"m.py": NO_STATE.encode()}}
    fake_collection(monkeypatch, cands, programs)
    rows = tu.collect_rows(["a.yaml"])
    assert [(r["plain"], r["nest"], r["priv"]) for r in rows] == [
        (False, True, False),
        (False, False, False),
    ]


def test_collect_rows_counts_every_sample_plain_without_design_hints(monkeypatch):
    programs = {"a": {"m.py": PRIVATE.encode()}}
    fake_collection(monkeypatch, [candidate("a", samples=(5,))], programs, hints=())
    assert tu.collect_rows(["a.yaml"])[0]["plain"] is True


def test_design_table_prints_only_cells_with_trials(capsys):
    rows = [
        row(undo=True, score=2),
        row(undo=None, score=0),
        row(plain=False, nest=True, priv=False),
    ]
    tu.design_table(rows)
    assert capsys.readouterr().out.splitlines()[2:] == [
        "| plain | no | all private | 2 | 1 of 1 | 1.00 |",
        "| copy example | yes | some public | 1 | 0 of 0 | 0.00 |",
    ]


def test_prompt_totals_prints_one_line_per_prompt(capsys):
    rows = [row(undo=True, score=3), row(undo=False, score=1), row(plain=False, undo=True, score=2)]
    tu.prompt_totals(rows)
    assert capsys.readouterr().out.splitlines() == [
        "plain: 2 trials, undo 1 of 2, mean score 2.00",
        "copy example: 1 trials, undo 1 of 1, mean score 2.00",
    ]


def test_per_task_prints_plain_and_example_undo_counts_in_task_order(capsys):
    rows = [row("t2", undo=True), row("t1", undo=False), row("t1", plain=False, undo=True)]
    rows.append(row("t1", plain=False, undo=None))
    tu.per_task(rows)
    assert capsys.readouterr().out.splitlines() == [
        "",
        "Per task, undo works when reached (plain / copy example):",
        "  t1: 0/1 / 1/1",
        "  t2: 1/1 / 0/0",
    ]


def test_main_prints_the_tables_in_order(monkeypatch, capsys):
    monkeypatch.setattr(tu, "collect_rows", lambda: [row(undo=True, score=1)])
    tu.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("| Prompt | Nested | State |")
    assert lines[3] == ""
    assert lines[4].startswith("plain: 1 trials")
    assert lines[-1] == "  t1: 1/1 / 0/0"
