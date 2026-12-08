"""Is the property that undo_mechanism.md leaves open "all state in one
attribute"? Post hoc and observational. Run from harness/scripts (PYTHONPATH=.)
with the old eval task files checked out.

1. Every history-suite eval writer's edited passing programs, not nested,
   split by private state and by how many attributes __init__ sets on self.
2. The counterfactual labelling trials on the train tasks, by arm and by
   the number of state attributes.

Part 1 reads the store only (diagnostics.load_records) for the writer groups
of nesting_probe.WRITERS plus the three found-design writers; within (writer,
task) cells it compares programs with one state attribute against those with
several (bootstrap over cells), and correlates, over writers, the share of
trials with each property against the mean score. Part 2 reads
../results/counterfactual (manifest.json, the program versions and
trials.jsonl).

Usage (from harness/scripts, inside WSL, with the old eval task files checked out):
    PYTHONPATH=. ../.venv/bin/python state_container_observe.py
"""

import json
import math
import os
import random
from collections import defaultdict
from pathlib import Path

from design_classes import source
from diagnostics import load_records
from nesting_probe import CONFIG, WRITERS, mean, nested, private_state, state_attrs

from harness.config import load_config
from harness.registry import load_tasks

FOUND = ["_hist2_rpo_d_reflect", "_hist2_rpo_d_reflect_s43", "_hist2_rpo_d_reflect_s44"]
GROUPS = {**WRITERS, "found": FOUND}
COUNTERFACTUAL = Path("../results/counterfactual")  # the labelling run of part 2


def eval_rows(suffixes):
    """One dict per trial (w, task, n, nest, priv, undo, score) of each writer's
    edited passing programs; n is the number of state attributes __init__ sets,
    undo is None when the sequence did not reach an undo step. Writers without a
    config file are skipped."""
    rows = []
    for suf in suffixes:
        path = CONFIG.format(suf)
        if not os.path.exists(path):
            continue
        cfg = load_config(path)
        tasks = load_tasks(cfg.tasks)
        records, programs = load_records(cfg)
        for record in records:
            task = tasks[record.task_id]
            for c in record.candidates:
                if not c.initially_passed or not c.trials:
                    continue
                code = source(programs[c.candidate_id])
                n = len(state_attrs(code)[1])
                nest, priv = bool(nested(code)), private_state(code)
                for (seq_id, _rep), steps in c.trials.items():
                    # walk the sequence up to the first step that did not succeed
                    score, undo = 0, None
                    for i, step in enumerate(task.sequence(seq_id).steps, 1):
                        status = steps.get(i)
                        if status is None:
                            break
                        if step.change.kind == "undo":
                            undo = status == "success"
                        if status != "success":
                            break
                        score += 1
                    rows.append(
                        {
                            "w": suf,
                            "task": record.task_id,
                            "n": n,
                            "nest": nest,
                            "priv": priv,
                            "undo": undo,
                            "score": score,
                        }
                    )
    return rows


def undo_str(sel):
    """Format undo success over the trials that reached undo, or "-" if none did."""
    u = [r["undo"] for r in sel if r["undo"] is not None]
    return f"{sum(u)} of {len(u)} ({mean(u):.0%})" if u else "-"


def boot(diffs, n=20000, seed=20261206):
    """Return the mean difference and its 95% percentile bootstrap interval (lo, hi)."""
    rng = random.Random(seed)
    ms = sorted(mean([diffs[rng.randrange(len(diffs))] for _ in diffs]) for _ in range(n))
    return mean(diffs), ms[int(0.025 * n)], ms[int(0.975 * n) - 1]


def within(rows, value):
    """single - several state attributes, within (writer, task) cells."""
    # cell -> (values with one state attribute, values with several); rows
    # whose value is None (e.g. undo not reached) are left out
    cells = defaultdict(lambda: ([], []))
    for r in rows:
        v = value(r)
        if v is not None:
            cells[(r["w"], r["task"])][0 if r["n"] == 1 else 1].append(float(v))
    diffs = [mean(a) - mean(b) for a, b in cells.values() if a and b]
    if not diffs:
        return "no cells with both"
    d, lo, hi = boot(diffs)
    return f"{d:+.2f} ({lo:+.2f} to {hi:+.2f}), {len(diffs)} cells"


def eval_table(every) -> None:
    """Print part 1's table: not-nested trials per group, by privacy and attribute count."""
    print("## 1. Eval tasks, not-nested programs\n")
    print("| Writers | State | Attributes | Trials | Undo works, when reached | Mean score |")
    print("|---|---|---|---:|---:|---:|")
    for g, rows in every.items():
        for priv in (True, False):
            for one in (True, False):
                sel = [
                    r for r in rows if not r["nest"] and r["priv"] is priv and (r["n"] == 1) == one
                ]
                if sel:
                    print(
                        f"| {g} | {'all private' if priv else 'some public'} | "
                        f"{'one' if one else 'several'} | {len(sel)} | {undo_str(sel)} | "
                        f"{mean([r['score'] for r in sel]):.2f} |"
                    )


def within_lines(every) -> None:
    """Print the one - several attribute differences within writer and task cells,
    for the trained writers' not-nested private programs and for all writers."""
    trained = [r for g in ("D", "other trained", "found") for r in every[g]]
    np_ = [r for r in trained if not r["nest"] and r["priv"] is True]
    print(
        "\nTrained writers, not nested and private, one - several attributes, "
        "within writer and task:"
    )
    print("  undo:", within(np_, lambda r: r["undo"]))
    print("  score:", within(np_, lambda r: r["score"]))
    allnp = [r for rows in every.values() for r in rows if not r["nest"]]
    print("All writers, not nested, one - several:")
    print("  undo:", within(allnp, lambda r: r["undo"]))
    print("  score:", within(allnp, lambda r: r["score"]))


def attribute_shares(every) -> None:
    """Print each group's share of trials whose program has one state attribute."""
    print("\nAttribute counts, share of trials with one state attribute, per group:")
    for g, rows in every.items():
        print(f"  {g}: {mean([r['n'] == 1 for r in rows]):.0%} of {len(rows)}")


def share_correlations(every) -> None:
    """Print, over writers, the correlation of each property's trial share with the
    mean score (share-score correlation, with and without the new property)."""
    ws = sorted({r["w"] for rows in every.values() for r in rows})
    allrows = [r for rows in every.values() for r in rows]
    for label, f in (
        ("not nested, private", lambda r: not r["nest"] and r["priv"] is True),
        (
            "not nested, private, one attribute",
            lambda r: not r["nest"] and r["priv"] is True and r["n"] == 1,
        ),
        ("not nested, one attribute", lambda r: not r["nest"] and r["n"] == 1),
    ):
        xs = [mean([f(r) for r in allrows if r["w"] == w]) for w in ws]
        ys = [mean([r["score"] for r in allrows if r["w"] == w]) for w in ws]
        mx, my = mean(xs), mean(ys)
        sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys, strict=True))
        sxx = sum((a - mx) ** 2 for a in xs)
        syy = sum((b - my) ** 2 for b in ys)
        r = sxy / math.sqrt(sxx * syy)  # Pearson correlation
        print(f"{len(ws)} writers, share '{label}' vs mean score: correlation {r:.2f}")


def train_table(base=COUNTERFACTUAL) -> None:
    """Print part 2: the counterfactual labelling trials by arm and attribute count,
    and how many rewritten programs have one state attribute."""
    print("\n## 2. Train tasks, counterfactual labelling trials\n")
    man = json.loads((base / "manifest.json").read_text())
    n_of = {}  # (candidate, arm) -> number of state attributes of that version
    for p in man["programs"]:
        for arm in ("original", "rewritten"):
            code = (base / p["task"] / p["candidate"][:12] / arm / p["file"]).read_text()
            n_of[(p["candidate"], arm)] = len(state_attrs(code)[1])
    trials = [json.loads(line) for line in (base / "trials.jsonl").read_text().splitlines()]
    print("| Arm | Attributes | Trials | Undo works, when reached | Mean score |")
    print("|---|---|---:|---:|---:|")
    for arm in ("original", "rewritten"):
        for one in (True, False):
            sel = [
                t for t in trials if t["arm"] == arm and (n_of[(t["candidate"], arm)] == 1) == one
            ]
            u = [s["status"] == "success" for t in sel for s in t["steps"] if s["kind"] == "undo"]
            if sel:
                print(
                    f"| {arm} | {'one' if one else 'several'} | {len(sel)} | "
                    f"{sum(u)} of {len(u)} | {mean([t['score'] for t in sel]):.2f} |"
                )
    print(
        "Rewritten programs with one state attribute:",
        sum(n_of[(p["candidate"], "rewritten")] == 1 for p in man["programs"]),
        "of",
        len(man["programs"]),
    )


def main() -> None:
    """Print part 1 for every writer group, then part 2."""
    every = {g: eval_rows(s) for g, s in GROUPS.items()}
    eval_table(every)
    within_lines(every)
    attribute_shares(every)
    share_correlations(every)
    train_table()


if __name__ == "__main__":
    main()
