"""The same history-suite programs edited by two editors.

Reads the store only. Every history-suite eval writer's stored programs
were edited by the 14B editor (configs rtx5070_hist2_eval*.yaml) and again
by a second editor (the same configs with a suffix, e.g. _phi4; see
results/hist2_second_editor.md). For each program edited by both, it takes
the mean score under each editor (changes done before the first failure,
mean over sequences and repetitions) and prints:

- the correlation of the two scores within tasks (each task's mean taken
  out first), over all writers' programs and within each design class
  (`design_classes.py`), with a bootstrap over tasks;
- each writer's mean over its tasks under each editor;
- the correlation, over (writer, task), of a writer's gain over the base
  writer under each editor.

Computed after the second editor's results (post hoc).

Usage (from harness/scripts, inside WSL, with the 4 eval tasks' files from
before c066f99 checked out as for the eval):
    PYTHONPATH=. ../.venv/bin/python hist2_two_editors.py --suffix _phi4
"""

import argparse
import random
from collections import defaultdict

from design_classes import classify, mean, source
from diagnostics import scored_programs
from hist2_design_within import CONFIG, WRITERS

from harness.config import load_config


def program_means(path):
    """task -> candidate id -> (mean score, design class), edited passing programs."""
    scores, records, programs = scored_programs(load_config(path))
    out = defaultdict(dict)
    for record in records:
        for c in record.candidates:
            reps = scores[record.task_id].get(c.candidate_id)
            if not c.initially_passed or reps is None:
                continue
            out[record.task_id][c.candidate_id] = (
                mean([mean(r) for r in reps]),
                classify(source(programs[c.candidate_id])),
            )
    return out


def pearson(xs, ys):
    """Return Pearson correlation, or NaN when either input has no variance."""
    mx, my = mean(xs), mean(ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / (sxx * syy) ** 0.5 if sxx and syy else float("nan")


def within_task_r(by_task, n=5000, seed=20261105):
    """Correlation of task-centred scores, with a bootstrap over tasks."""
    tasks = sorted(by_task)

    def r_of(ts):
        """Pool task-centred scores for the selected tasks and correlate them."""
        xs, ys = [], []
        for t in ts:
            pts = by_task[t]
            mx, my = mean([p[0] for p in pts]), mean([p[1] for p in pts])
            xs += [p[0] - mx for p in pts]
            ys += [p[1] - my for p in pts]
        return pearson(xs, ys)

    rng = random.Random(seed)
    boots = [r_of([tasks[rng.randrange(len(tasks))] for _ in tasks]) for _ in range(n)]
    boots = sorted(b for b in boots if b == b)
    return r_of(tasks), boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]


def main() -> None:
    """Compare program-level editing scores from two editor configurations."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--suffix", required=True, help="second editor's config suffix, e.g. _phi4")
    args = parser.parse_args()
    writers = {w: s for w, s in WRITERS.items() if w != "control"}
    first = {w: program_means(CONFIG.format(s)) for w, s in writers.items()}
    second = {w: program_means(CONFIG.format(s + args.suffix)) for w, s in writers.items()}

    by_task = defaultdict(list)
    for w in writers:
        for t, progs in first[w].items():
            for cid, (a, kind) in progs.items():
                if cid in second[w].get(t, {}):
                    by_task[t].append((a, second[w][t][cid][0], kind))
    n = sum(len(v) for v in by_task.values())
    r, lo, hi = within_task_r(by_task)
    print(f"Programs edited by both editors: {n} on {len(by_task)} tasks")
    print(f"Within-task correlation, all programs: {r:.2f} ({lo:.2f} to {hi:.2f})")
    for kind in sorted({p[2] for v in by_task.values() for p in v}):
        sub = {t: [p for p in v if p[2] == kind] for t, v in by_task.items()}
        sub = {t: v for t, v in sub.items() if len(v) >= 2}
        r, lo, hi = within_task_r(sub)
        count = sum(len(v) for v in sub.values())
        print(f"  {kind} programs only ({count}): {r:.2f} ({lo:.2f} to {hi:.2f})")

    print("\n| Writer | Tasks | First editor | Second editor |")
    print("|---|---:|---:|---:|")
    for w in writers:
        ts = [t for t in first[w] if first[w][t] and second[w].get(t)]
        a = mean([mean([v[0] for v in first[w][t].values()]) for t in ts])
        b = mean([mean([v[0] for v in second[w][t].values()]) for t in ts])
        print(f"| {w} | {len(ts)} | {a:.2f} | {b:.2f} |")

    gains = []
    for w in writers:
        if w == "base":
            continue
        for t in first[w]:
            cells = (first[w][t], second[w].get(t), first["base"].get(t), second["base"].get(t))
            if all(cells):
                fw, sw, fb, sb = ([v[0] for v in c.values()] for c in cells)
                gains.append((mean(fw) - mean(fb), mean(sw) - mean(sb)))
    a, b = [g[0] for g in gains], [g[1] for g in gains]
    print(
        f"\nGain over base per (writer, task), {len(gains)} cells: correlation "
        f"{pearson(a, b):.2f}; mean {mean(a):+.2f} (first editor), {mean(b):+.2f} (second)"
    )


if __name__ == "__main__":
    main()
