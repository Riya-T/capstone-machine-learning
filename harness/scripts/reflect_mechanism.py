"""Per-writer mechanism numbers (undo_mechanism.md section 1) for new
writers, by default the found-design ones, and the share-score line of the
17 earlier writers used to predict their mean scores.

Three parts, all over the trials of each writer's edited passing programs
(nesting_probe.trial_rows; reads the store only):

1. Per writer: the share of trials whose program is nested, not nested with
   all state private, and not nested with some state public; undo success
   when the sequence reaches it; and the mean score (changes before the first
   failure). The base writer first, then each new writer and all of them.
2. The new writers' trials split by nesting and state privacy.
3. The line fitted over the 17 earlier writers (nesting_probe.WRITERS) from
   the share of not-nested, all-private trials to the mean score; each new
   writer's predicted and actual score; and the correlation with the new
   writers added (labelled "20 writers", for the three found ones).

Usage (from harness/scripts, inside WSL, with the old task files checked out):
    PYTHONPATH=. ../.venv/bin/python reflect_mechanism.py
    PYTHONPATH=. ../.venv/bin/python reflect_mechanism.py _hinted_commit _hist2_distill

Each argument is an eval-config suffix (../configs/rtx5070_hist2_eval{suffix}.yaml);
with none, the three found-design writers in FOUND are used.
"""

import math
import sys

from nesting_probe import WRITERS, mean, trial_rows

# The found-design writers, used when no eval-config suffix is given.
FOUND = [
    "_hist2_rpo_d_reflect",
    "_hist2_rpo_d_reflect_s43",
    "_hist2_rpo_d_reflect_s44",
]

# Each trial row from trial_rows is a tuple (suffix, task, copy label, nested,
# undo works or None when not reached, score, all state private or None), so
# r[3] is nested, r[4] undo, r[5] score and r[6] private below.


def share(sel):
    """Return the fraction of selected trials that are private and non-nested."""
    return mean([not r[3] and r[6] is True for r in sel])


def row(name, sel):
    """Print the mechanism and outcome summary for one writer group."""
    undo = [r[4] for r in sel if r[4] is not None]
    pub = mean([not r[3] and r[6] is False for r in sel])
    print(
        f"| {name} | {len(sel)} | {mean([r[3] for r in sel]):.0%} | {share(sel):.0%} | "
        f"{pub:.0%} | {sum(undo)} of {len(undo)} | {mean([r[5] for r in sel]):.2f} |"
    )


def writer_table(base, found, suffixes) -> None:
    """Print part 1: the base writer, each new writer, then all new writers together."""
    print(
        "| Writer | Trials | Nested | Not nested, all private | Not nested, some public "
        "| Undo works, when reached | Mean score |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|")
    row("base", base)
    for suf in suffixes:
        row(suf, [r for r in found if r[0] == suf])
    row("found, all 3", found)  # the label names the default three writers


def design_table(found) -> None:
    """Print part 2: the new writers' trials by nesting and state privacy (empty cells left out)."""
    print(
        "| Found writers | Nested | State attributes | Trials "
        "| Undo works, when reached | Mean score |"
    )
    print("|---|---|---|---:|---:|---:|")
    for nest in (False, True):
        for private in (True, False):
            # private_state is None for programs without state attributes; they
            # fall in neither cell
            sel = [r for r in found if r[3] == nest and r[6] is private]
            if sel:
                undo = [r[4] for r in sel if r[4] is not None]
                state = "all private" if private else "some public"
                print(
                    f"| found | {'yes' if nest else 'no'} | {state} | {len(sel)} "
                    f"| {sum(undo)} of {len(undo)} | {mean([r[5] for r in sel]):.2f} |"
                )


def moments(xs, ys):
    """Return the means and centred sums of paired values: (mx, my, sxy, sxx, syy)."""
    mx, my = mean(xs), mean(ys)
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys, strict=True))
    sxx = sum((a - mx) ** 2 for a in xs)
    syy = sum((b - my) ** 2 for b in ys)
    return mx, my, sxy, sxx, syy


def writer_points(rows):
    """Return (shares, mean scores) with one point per writer suffix, in sorted order."""
    xs, ys = [], []
    for suf in sorted({r[0] for r in rows}):
        sel = [r for r in rows if r[0] == suf]
        xs.append(share(sel))
        ys.append(mean([r[5] for r in sel]))
    return xs, ys


def prediction_lines(everyone, found, suffixes) -> None:
    """Print part 3: the earlier writers' share-score line, each new writer's predicted
    and actual mean score, and the correlation with the new writers added."""
    xs, ys = writer_points(everyone)
    mx, my, sxy, sxx, syy = moments(xs, ys)
    slope = sxy / sxx  # least-squares slope of score on share
    print(
        f"17 writers: correlation {sxy / math.sqrt(sxx * syy):.2f}, "
        f"score = {my - slope * mx:.2f} + {slope:.2f} * share"
    )
    for suf in suffixes:
        sel = [r for r in found if r[0] == suf]
        s, y = share(sel), mean([r[5] for r in sel])
        print(f"{suf}: share {s:.0%}, predicted {my + slope * (s - mx):.2f}, actual {y:.2f}")
    xs2 = xs + [share([r for r in found if r[0] == s]) for s in suffixes]
    ys2 = ys + [mean([r[5] for r in found if r[0] == s]) for s in suffixes]
    _, _, sxy, sxx, syy = moments(xs2, ys2)
    print(f"20 writers: correlation {sxy / math.sqrt(sxx * syy):.2f}")


def main(argv=None) -> None:
    """Print all three parts for the writers named in argv (default sys.argv[1:]),
    or for FOUND when no suffix is given."""
    suffixes = (sys.argv[1:] if argv is None else list(argv)) or FOUND
    old = {g: trial_rows(s) for g, s in WRITERS.items()}
    everyone = [r for rows in old.values() for r in rows]
    found = trial_rows(suffixes)
    writer_table(old["base"], found, suffixes)
    print()
    design_table(found)
    print()
    prediction_lines(everyone, found, suffixes)


if __name__ == "__main__":
    main()
