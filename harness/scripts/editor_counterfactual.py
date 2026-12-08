"""The commit point under a second editor (docs/progress_report.md, "Second
editor on the commit point", planned before the run).

Every counterfactual label in results/counterfactual comes from one editor,
Qwen2.5-Coder-14B, of the writer's own model family. Here Phi-4 (14B,
Microsoft; it passed the usability check of "Second editor") edits the
original, copy and commit versions of the same 80 programs: those with all
four versions labelled by the 14B editor on every sequence. Same sequences
and the same seeds as the 14B's trials; only the editor model and its reply
settings change (configs/rtx5070_hist_train_hints2_phi4.yaml). Each program
gets all three versions before the next, so a time budget leaves whole
programs. Its own label store, so the 14B's save table is unchanged.

Usage (from harness/scripts, inside WSL):
    PYTHONPATH=. ../.venv/bin/python editor_counterfactual.py run --hours 14
    PYTHONPATH=. ../.venv/bin/python editor_counterfactual.py report

`run` appends one row per trial to results/counterfactual/phi4_trials.jsonl
and skips the (program, version, sequence) trials already there, so a rerun
resumes; --store sets Phi-4's answer cache (default PHI4_STORE). `report`
prints the version table and the three comparisons for Phi-4, the same for
the 14B editor on the same programs, and where Phi-4's answers save the state.
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from collections import defaultdict
from pathlib import Path

import commit_counterfactual as cc
from commit_counterfactual import ARMS as ARMS4
from commit_counterfactual import MANIFEST, TRIALS
from copy_counterfactual import TRIALS as COPY_TRIALS
from copy_counterfactual import compare, load, undo_counts
from counterfactual_pairs import EDIT_CONFIG, OUT, leading
from design_probe import run_trial
from nesting_probe import mean

from harness.config import load_config

CONFIG = "../configs/rtx5070_hist_train_hints2_phi4.yaml"
ARMS = ("original", "copy", "commit")
PHI4_TRIALS = OUT / "phi4_trials.jsonl"
PHI4_STORE = "/home/pc/counterfactual/store_phi4"


def programs() -> list[dict]:
    """The 80 programs with all four versions labelled by the 14B editor."""
    labelled, _, _ = load(ARMS4, MANIFEST, (COPY_TRIALS, TRIALS))
    return labelled


def run(args) -> None:
    """Edit every version of each program with Phi-4 on the 14B's sequences and
    seeds until args.hours run out, appending each trial to PHI4_TRIALS."""
    # imported here so `report` and the tests need no sandbox or model code
    from harness.collection.editor import Editor
    from harness.models.backends import CachedBackend, derive_seed, make_backend
    from harness.registry import load_tasks
    from harness.sandbox.evaluator import Evaluator
    from harness.sandbox.runner import make_runner
    from harness.store import Store

    logging.basicConfig(level=logging.WARNING)
    cfg = load_config(Path(CONFIG))
    base = load_config(Path(EDIT_CONFIG))
    if cfg.seed != base.seed or cfg.tasks.max_sequences != base.tasks.max_sequences:
        raise SystemExit("the second editor's config must keep the 14B's seed and sequences")
    tasks = load_tasks(cfg.tasks)
    runner = make_runner(cfg, owner="counterfactual")
    runner.ensure_image()
    evaluator = Evaluator(runner, workers=cfg.execution.sandbox_workers)
    editor = Editor(cfg.editor, evaluator)
    done = set()  # (candidate, arm, sequence) trials already written, skipped on a rerun
    if PHI4_TRIALS.exists():
        for line in PHI4_TRIALS.read_text().splitlines():
            r = json.loads(line)
            done.add((r["candidate"], r["arm"], r["sequence"]))
    deadline = time.time() + args.hours * 3600
    progs = programs()
    print(f"editor {cfg.editor.backend.model}, {len(progs)} programs", flush=True)
    with Store(Path(args.store)) as store, PHI4_TRIALS.open("a", encoding="utf-8") as out:
        for m in progs:
            if time.time() > deadline:
                print("time budget reached", flush=True)
                break
            task = tasks[m["task"]]
            for arm in ARMS:
                path = OUT / m["task"] / m["candidate"][:12] / arm / m["file"]
                program = {m["file"]: path.read_bytes()}
                for seq in task.sequences[: cfg.tasks.max_sequences or None]:
                    if (m["candidate"], arm, seq.id) in done:
                        continue
                    # the seed of every version's 14B trials on this sequence
                    seed = derive_seed(
                        cfg.seed, task.id, m["candidate"], seq.id, 0, "counterfactual"
                    )
                    backend = CachedBackend(make_backend(cfg.editor.backend, seed), store)
                    steps = run_trial(editor, evaluator, backend, program, seq)
                    # tag each step with its change kind (undo_counts looks for "undo")
                    for row, step in zip(steps, seq.steps, strict=False):
                        row["kind"] = step.change.kind
                    row = {
                        "task": m["task"],
                        "candidate": m["candidate"],
                        "arm": arm,
                        "sequence": seq.id,
                        "editor": cfg.editor.backend.model,
                        "steps": steps,
                        "score": leading(steps),
                    }
                    out.write(json.dumps(row) + "\n")
                    out.flush()
                    print(
                        f"{m['task']} {m['candidate'][:12]} {arm} {seq.id}: score "
                        f"{row['score']} " + " ".join(s["status"] for s in steps),
                        flush=True,
                    )


def load_phi4():
    """The programs with all three versions edited by Phi-4 on the 14B's
    sequences, with Phi-4's scores and steps."""
    progs = programs()
    _, scores14, _ = load(ARMS4, MANIFEST, (COPY_TRIALS, TRIALS))
    scores, steps = defaultdict(dict), {}
    if PHI4_TRIALS.exists():
        for line in PHI4_TRIALS.read_text().splitlines():
            r = json.loads(line)
            scores[(r["candidate"], r["arm"])][r["sequence"]] = r["score"]
            steps[(r["candidate"], r["arm"], r["sequence"])] = r["steps"]
    # complete: every version edited on exactly the sequences of the 14B's original
    labelled = [
        m
        for m in progs
        if all(
            set(scores.get((m["candidate"], a), {})) == set(scores14[(m["candidate"], "original")])
            for a in ARMS
        )
    ]
    return labelled, scores, steps


def table(labelled, scores, steps) -> None:
    """Print, per version, the mean score over programs and undo success when reached."""
    print("| Version | Mean changes before the first failure | Undo works, when reached |")
    print("|---|---:|---:|")
    ids = {m["candidate"] for m in labelled}
    for arm in ARMS:
        ok, reached = undo_counts(labelled, steps, arm)
        # each program's mean over its sequences, then the mean over programs
        sc = mean([mean(list(scores[(c, arm)].values())) for c in ids])
        print(f"| {arm} | {sc:.2f} | {ok} of {reached} |")


def report(_args) -> None:
    """Print Phi-4's table and comparisons, the 14B's on the same programs, and
    the save table of Phi-4's cached answers."""
    labelled, scores, steps = load_phi4()
    print(f"Phi-4: programs with all three versions edited on every sequence: {len(labelled)}\n")
    table(labelled, scores, steps)
    print()
    print("Q1. Commit - copy (primary):", compare(labelled, scores, "copy", "commit"))
    print("Q2. Copy - original:", compare(labelled, scores, "original", "copy"))
    print("Q3. Commit - original:", compare(labelled, scores, "original", "commit"))
    print()
    # The same programs with the 14B editor, for reference.
    _, s14, st14 = load(ARMS4, MANIFEST, (COPY_TRIALS, TRIALS))
    print("The 14B editor on the same programs:\n")
    table(labelled, s14, st14)
    print()
    print("14B commit - copy:", compare(labelled, s14, "copy", "commit"))
    print("14B commit - original:", compare(labelled, s14, "original", "commit"))
    print()
    cc.STORE = PHI4_STORE  # Phi-4's answers
    cc.save_table()


def main() -> None:
    """Parse the subcommand (run or report) and its options, then run it."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("--hours", type=float, default=14.0)
    p.add_argument("--store", default=PHI4_STORE)
    sub.add_parser("report")
    args = parser.parse_args()
    {"run": run, "report": report}[args.cmd](args)


if __name__ == "__main__":
    main()
