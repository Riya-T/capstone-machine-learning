"""Which undo design did the editor write, and does it predict success?

Post hoc (2026-12-02), after the nesting probe (`nesting_probe.py`) found no
effect. Each program after the undo step gets one of these labels:

- state save: undo assigns a saved copy back to a whole state attribute
  (`self._vaults = ...`, or clear() then update()/extend() from a copy).
- opposite: undo calls the class's own state-changing methods to do the
  opposite of the recorded call (withdraw what a deposit added).
- entries: undo edits single entries (`self._vaults[name] = saved`).
- no undo, unparsable.

Subcommands (from harness/scripts, inside WSL, PYTHONPATH=.):

- `stored`: every history-suite eval writer's trials that reach the undo
  change. The program after the undo step comes from the run store; the
  rows are split by the original program: nested, or not nested with all
  state private or with some public. Also counts the not-nested programs
  that have a public method calling a private state-changing method
  ("composed" in `nesting_probe.py`). Needs the 4 eval tasks' files from
  before c066f99, as `nesting_probe.py observe` does.
- `probe --kind K`: the same labels for a probe's edited programs
  (`results/<kind>_probe/<task>/<id>/<arm>/edited/`, saved by
  `nesting_probe.py run`, or by `run --replay` for finished trials).

Usage (from harness/scripts, inside WSL):
    PYTHONPATH=. ../.venv/bin/python undo_designs.py stored
    PYTHONPATH=. ../.venv/bin/python undo_designs.py probe --kind nesting
    PYTHONPATH=. ../.venv/bin/python undo_designs.py probe --kind privacy \
        --out ../results/privacy_probe
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

import nesting_probe as n
from design_classes import source
from diagnostics import Keys, load_records, make_runner, sandbox_owner

from harness.config import load_config
from harness.registry import load_tasks
from harness.store import Store


def main_class(tree):
    """The class with an undo method, else the one with the most methods."""
    found = [c for c in ast.walk(tree) if isinstance(c, ast.ClassDef)]
    with_undo = [
        c for c in found if any(isinstance(f, ast.FunctionDef) and f.name == "undo" for f in c.body)
    ]
    pool = with_undo or found
    return max(pool, key=lambda c: len(c.body)) if pool else None


def whole(node):
    """x for self.x itself (not self.x[...] or self.x.y), else None."""
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        return node.attr if node.value.id == "self" else None
    return None


def design(code: str) -> str:
    """Classify undo behavior as state-save, opposite-operation, or entries."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return "unparsable"
    cls = main_class(tree)
    methods = {f.name: f for f in cls.body if isinstance(f, ast.FunctionDef)} if cls else {}
    undo = methods.get("undo")
    if undo is None:
        return "no undo"
    state = set()
    if "__init__" in methods:
        for node in ast.walk(methods["__init__"]):
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                state |= {n.self_attr(t) for t in targets} - {None}
    # the history: what undo pops from
    state -= {
        n.self_attr(c.func.value)
        for c in ast.walk(undo)
        if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == "pop"
    }
    # undo and the private helpers it calls
    bodies = [undo] + [
        methods[c.func.attr]
        for c in n.self_calls(undo, methods)
        if c.func.attr.startswith("_") and c.func.attr != "undo"
    ]
    for body in bodies:
        cleared = {
            whole(c.func.value)
            for c in ast.walk(body)
            if isinstance(c, ast.Call)
            and isinstance(c.func, ast.Attribute)
            and c.func.attr == "clear"
        }
        for node in ast.walk(body):
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    elts = t.elts if isinstance(t, ast.Tuple) else [t]
                    if any(whole(e) in state for e in elts):
                        return "state save"
            if isinstance(node, ast.Call):
                f = node.func
                if isinstance(f, ast.Name) and f.id == "setattr":
                    return "state save"
                if (
                    isinstance(f, ast.Attribute)
                    and f.attr == "update"
                    and isinstance(f.value, ast.Attribute)
                    and f.value.attr == "__dict__"
                ):
                    return "state save"
                if (
                    isinstance(f, ast.Attribute)
                    and f.attr in ("update", "extend")
                    and whole(f.value) in state
                    and whole(f.value) in cleared
                ):
                    return "state save"
    changing = n.changing_methods(cls) - {"undo"}
    if any(n.self_calls(body, changing) for body in bodies):
        return "opposite"
    return "entries"


def group(code: str) -> str:
    """Classify whether program state is nested and private or public."""
    if n.nested(code):
        return "nested"
    return "not nested, private" if n.private_state(code) else "not nested, public"


def table(rows, title) -> None:
    """Print undo success counts grouped by state and design classification."""
    t = defaultdict(lambda: [0, 0])
    for r in rows:
        t[(r["group"], r["design"])][0] += r["works"]
        t[(r["group"], r["design"])][1] += 1
    print(f"\n{title}")
    for (g, d), (w, k) in sorted(t.items()):
        print(f"  {g:20s} {d:11s} undo works {w:4d} of {k:4d} ({w / k:.0%})")


def stored(_args) -> None:
    """Summarize undo designs and outcomes from already collected trials."""
    rows, composed = [], Counter()
    for writers, suffixes in n.WRITERS.items():
        for suf in suffixes:
            path = n.CONFIG.format(suf)
            if not os.path.exists(path):
                continue
            cfg = load_config(path)
            tasks = load_tasks(cfg.tasks)
            image_id = make_runner(cfg, owner=sandbox_owner(cfg)).existing_image_id()
            editor_hash = Keys.of(cfg, image_id).editor
            records, programs = load_records(cfg)
            db = sqlite3.connect(f"file:{Path(cfg.runs_dir) / 'harness.sqlite'}?mode=ro", uri=True)
            with Store(cfg.runs_dir) as store:
                for record in records:
                    task = tasks[record.task_id]
                    for c in record.candidates:
                        if not c.initially_passed or not c.trials:
                            continue
                        code = source(programs[c.candidate_id])
                        g = group(code)
                        if g != "nested":
                            composed[bool(n.composed(code))] += 1
                        for (seq_id, rep), steps in c.trials.items():
                            for i, step in enumerate(task.sequence(seq_id).steps, 1):
                                status = steps.get(i)
                                if status is None:
                                    break
                                if step.change.kind == "undo":
                                    blob = db.execute(
                                        "select output_blob from checkpoints where task_id=? "
                                        "and candidate_id=? and sequence_id=? and rep=? "
                                        "and editor_cfg_hash=? and step=?",
                                        (
                                            record.task_id,
                                            c.candidate_id,
                                            seq_id,
                                            rep,
                                            editor_hash,
                                            i,
                                        ),
                                    ).fetchone()
                                    d = "no output"
                                    if blob and blob[0]:
                                        d = design(source(store.get_blob(blob[0])))
                                    rows.append(
                                        {
                                            "writers": writers,
                                            "writer": suf or "base",
                                            "task": record.task_id,
                                            "group": g,
                                            "design": d,
                                            "works": status == "success",
                                        }
                                    )
                                    break
                                if status != "success":
                                    break
    for writers in n.WRITERS:
        table([r for r in rows if r["writers"] == writers], writers)
    table(rows, "all writers")
    print("\nShare of each design by group, all writers:")
    c = Counter((r["group"], r["design"]) for r in rows)
    for g in ("nested", "not nested, private", "not nested, public"):
        total = sum(v for (gg, _), v in c.items() if gg == g)
        shares = {d: f"{v} ({v / total:.0%})" for (gg, d), v in sorted(c.items()) if gg == g}
        print(f"  {g:20s} {shares}")
    other = [r for r in rows if r["design"] != "state save"]
    print(
        f"\nUndo works with any design but the state save: "
        f"{sum(r['works'] for r in other)} of {len(other)}"
    )
    print(
        "Not-nested programs with a public method calling a private state-changing "
        f"method: {composed[True]} of {sum(composed.values())}"
    )
    expected(rows)


def expected(rows) -> None:
    """How many of the nesting probe's programs should get undo if they did as
    well as the trained writers' not-nested private programs of their task."""
    _, entries = n.load_manifest(Path(n.KINDS["nesting"]["out"]))
    rate = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["writers"] in n.TRAINED and r["group"] == "not nested, private":
            rate[r["task"]][0] += r["works"]
            rate[r["task"]][1] += 1
    mix = Counter(m["task"] for m in entries)
    total, covered, p_none = 0.0, 0, 1.0
    for task, k in sorted(mix.items()):
        works, trials = rate.get(task, (0, 0))
        if trials:
            total += k * works / trials
            covered += k
            p_none *= (1 - works / trials) ** k
    print(
        f"Nesting probe: {total:.1f} of its {covered} programs on tasks with not-nested "
        f"private trained trials would get undo at those tasks' rates; chance of none "
        f"{p_none:.1e}"
    )


def probe(args) -> None:
    """Summarize undo implementation and outcome data from a probe run."""
    root = Path(args.out or n.KINDS[args.kind]["out"])
    arms, entries = n.load_manifest(root)
    status = {}
    for line in (root / "trials.jsonl").read_text().splitlines():
        r = json.loads(line)
        status[(r["candidate"], r["arm"])] = r["steps"][0]["status"]
    out = Counter()
    for m in entries:
        for arm in arms:
            path = root / m["task"] / m["candidate"][:12] / arm / "edited" / m["file"]
            if (m["candidate"], arm) not in status or not path.exists():
                continue
            out[(arm, design(path.read_text()), status[(m["candidate"], arm)])] += 1
    print(f"{root.name}: the editor's undo design and the outcome, per arm")
    for arm in arms:
        print(f"  {arm}:")
        for (a, d, s), k in sorted(out.items()):
            if a == arm:
                print(f"    {d:11s} {s:17s} {k}")


def main() -> None:
    """Dispatch stored-trial and direct-probe undo design analyses."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stored")
    p = sub.add_parser("probe")
    p.add_argument("--kind", choices=sorted(n.KINDS), default="nesting")
    p.add_argument("--out", help="default: the kind's results directory")
    args = parser.parse_args()
    {"stored": stored, "probe": probe}[args.cmd](args)


if __name__ == "__main__":
    main()
