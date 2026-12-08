"""Train tasks (history suite): undo success when reached, by the hint of
the sample (plain prompt vs the copy worked example) and by the program's
nesting and state privacy. Hints2 collections (D's training data). Post hoc.

Reads the store only (diagnostics.load_records), for every trial of each
passing program the editor worked on in the three hints2 train collections
(CONFIGS). A program counts as "plain" when any of its samples was drawn
with the empty design hint. Prints a table by prompt, nesting and state
privacy, the totals per prompt, and undo success per task.

Usage (from harness/scripts, inside WSL):
    PYTHONPATH=. ../.venv/bin/python train_undo_by_hint.py
"""

from pathlib import Path

from design_classes import source
from diagnostics import load_records
from nesting_probe import mean, nested, private_state

from harness.config import load_config
from harness.registry import load_tasks

CONFIGS = [
    "../configs/rtx5070_hist_train_hints2.yaml",
    "../configs/rtx5070_hist_train_hints2_f16.yaml",
    "../configs/rtx5070_hist_train_hints2_f32.yaml",
]


def is_plain(sample_indices, hints) -> bool:
    """True if any of the samples got the empty hint (hints cycle over sample indices)."""
    return any(hints[i % len(hints)] == "" for i in sample_indices)


def trial_outcome(sequence, steps):
    """Return (undo works, or None if not reached; changes before the first failure)
    for one trial, given the task's sequence and its step statuses by step number."""
    undo, score = None, 0
    for i, step in enumerate(sequence.steps, 1):
        status = steps.get(i)
        if status is None:  # the trial stopped before this step
            break
        if step.change.kind == "undo":
            undo = status == "success"
        if status != "success":
            break
        score += 1
    return undo, score


def collect_rows(configs=CONFIGS):
    """One dict per trial (cfg, task, plain, nest, priv, undo, score) over the
    passing programs with trials in each config's collection."""
    rows = []
    for path in configs:
        cfg = load_config(Path(path))
        hints = cfg.writer.design_hints or ("",)
        tasks = load_tasks(cfg.tasks)
        records, programs = load_records(cfg)
        for record in records:
            task = tasks[record.task_id]
            for c in record.candidates:
                if not c.initially_passed or not c.trials:
                    continue
                plain = is_plain(c.sample_indices, hints)
                code = source(programs[c.candidate_id])
                nest, priv = bool(nested(code)), private_state(code) is True
                for (seq_id, _rep), steps in c.trials.items():
                    undo, score = trial_outcome(task.sequence(seq_id), steps)
                    rows.append(
                        {
                            "cfg": Path(path).stem,
                            "task": record.task_id,
                            "plain": plain,
                            "nest": nest,
                            "priv": priv,
                            "undo": undo,
                            "score": score,
                        }
                    )
    return rows


def design_table(rows) -> None:
    """Print trials, undo success and mean score by prompt, nesting and state privacy."""
    print("| Prompt | Nested | State | Trials | Undo works, when reached | Mean score |")
    print("|---|---|---|---:|---:|---:|")
    for plain in (True, False):
        for nest in (False, True):
            for priv in (True, False):
                sel = [
                    r
                    for r in rows
                    if r["plain"] == plain and r["nest"] == nest and r["priv"] == priv
                ]
                u = [r["undo"] for r in sel if r["undo"] is not None]
                if sel:
                    print(
                        f"| {'plain' if plain else 'copy example'} | {'yes' if nest else 'no'} | "
                        f"{'all private' if priv else 'some public'} | {len(sel)} | "
                        f"{sum(u)} of {len(u)} | {mean([r['score'] for r in sel]):.2f} |"
                    )


def prompt_totals(rows) -> None:
    """Print, per prompt, the trials, undo success when reached and the mean score."""
    for plain in (True, False):
        sel = [r for r in rows if r["plain"] == plain]
        u = [r["undo"] for r in sel if r["undo"] is not None]
        print(
            f"{'plain' if plain else 'copy example'}: {len(sel)} trials, "
            f"undo {sum(u)} of {len(u)}, mean score {mean([r['score'] for r in sel]):.2f}"
        )


def per_task(rows) -> None:
    """Print undo success when reached per task, plain prompt / copy example."""
    print("\nPer task, undo works when reached (plain / copy example):")
    for t in sorted({r["task"] for r in rows}):
        out = []
        for plain in (True, False):
            u = [
                r["undo"]
                for r in rows
                if r["task"] == t and r["plain"] == plain and r["undo"] is not None
            ]
            out.append(f"{sum(u)}/{len(u)}")
        print(f"  {t}: {' / '.join(out)}")


def main() -> None:
    """Collect the trials of the three hints2 collections and print all tables."""
    rows = collect_rows()
    design_table(rows)
    print()
    prompt_totals(rows)
    per_task(rows)


if __name__ == "__main__":
    main()
