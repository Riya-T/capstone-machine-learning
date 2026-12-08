"""Train tasks (history suite): undo success when reached, by the hint of
the sample (plain prompt vs the copy worked example) and by the program's
nesting and state privacy. Hints2 collections (D's training data). Post hoc."""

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
rows = []
for path in CONFIGS:
    cfg = load_config(Path(path))
    hints = cfg.writer.design_hints or ("",)
    tasks = load_tasks(cfg.tasks)
    records, programs = load_records(cfg)
    for record in records:
        task = tasks[record.task_id]
        for c in record.candidates:
            if not c.initially_passed or not c.trials:
                continue
            plain = any(hints[i % len(hints)] == "" for i in c.sample_indices)
            code = source(programs[c.candidate_id])
            nest, priv = bool(nested(code)), private_state(code) is True
            for (seq_id, _rep), steps in c.trials.items():
                undo, score = None, 0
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
                        "cfg": Path(path).stem,
                        "task": record.task_id,
                        "plain": plain,
                        "nest": nest,
                        "priv": priv,
                        "undo": undo,
                        "score": score,
                    }
                )

print("| Prompt | Nested | State | Trials | Undo works, when reached | Mean score |")
print("|---|---|---|---:|---:|---:|")
for plain in (True, False):
    for nest in (False, True):
        for priv in (True, False):
            sel = [
                r for r in rows if r["plain"] == plain and r["nest"] == nest and r["priv"] == priv
            ]
            u = [r["undo"] for r in sel if r["undo"] is not None]
            if sel:
                print(
                    f"| {'plain' if plain else 'copy example'} | {'yes' if nest else 'no'} | "
                    f"{'all private' if priv else 'some public'} | {len(sel)} | "
                    f"{sum(u)} of {len(u)} | {mean([r['score'] for r in sel]):.2f} |"
                )
print()
for plain in (True, False):
    sel = [r for r in rows if r["plain"] == plain]
    u = [r["undo"] for r in sel if r["undo"] is not None]
    print(
        f"{'plain' if plain else 'copy example'}: {len(sel)} trials, undo {sum(u)} of {len(u)}, "
        f"mean score {mean([r['score'] for r in sel]):.2f}"
    )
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
