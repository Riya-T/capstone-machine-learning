"""Per-writer mechanism numbers (undo_mechanism.md section 1) for new
writers, by default the found-design ones, and the share-score line of the
17 earlier writers used to predict their mean scores. Run from
harness/scripts with the old task files checked out:

    PYTHONPATH=. ../.venv/bin/python reflect_mechanism.py [eval-config suffix ...]"""

import math
import sys

from nesting_probe import WRITERS, mean, trial_rows

FOUND = sys.argv[1:] or [
    "_hist2_rpo_d_reflect",
    "_hist2_rpo_d_reflect_s43",
    "_hist2_rpo_d_reflect_s44",
]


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


old = {g: trial_rows(s) for g, s in WRITERS.items()}
everyone = [r for rows in old.values() for r in rows]
found = trial_rows(FOUND)

print(
    "| Writer | Trials | Nested | Not nested, all private | Not nested, some public "
    "| Undo works, when reached | Mean score |"
)
print("|---|---:|---:|---:|---:|---:|---:|")
row("base", old["base"])
for suf in FOUND:
    row(suf, [r for r in found if r[0] == suf])
row("found, all 3", found)
print()
print(
    "| Found writers | Nested | State attributes | Trials | Undo works, when reached | Mean score |"
)
print("|---|---|---|---:|---:|---:|")
for nest in (False, True):
    for private in (True, False):
        sel = [r for r in found if r[3] == nest and r[6] is private]
        if sel:
            undo = [r[4] for r in sel if r[4] is not None]
            state = "all private" if private else "some public"
            print(
                f"| found | {'yes' if nest else 'no'} | {state} | {len(sel)} "
                f"| {sum(undo)} of {len(undo)} | {mean([r[5] for r in sel]):.2f} |"
            )
print()

xs, ys = [], []
for suf in sorted({r[0] for r in everyone}):
    sel = [r for r in everyone if r[0] == suf]
    xs.append(share(sel))
    ys.append(mean([r[5] for r in sel]))
mx, my = mean(xs), mean(ys)
sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys, strict=True))
sxx = sum((a - mx) ** 2 for a in xs)
syy = sum((b - my) ** 2 for b in ys)
slope = sxy / sxx
print(
    f"17 writers: correlation {sxy / math.sqrt(sxx * syy):.2f}, "
    f"score = {my - slope * mx:.2f} + {slope:.2f} * share"
)
for suf in FOUND:
    sel = [r for r in found if r[0] == suf]
    s, y = share(sel), mean([r[5] for r in sel])
    print(f"{suf}: share {s:.0%}, predicted {my + slope * (s - mx):.2f}, actual {y:.2f}")
xs2 = xs + [share([r for r in found if r[0] == s]) for s in FOUND]
ys2 = ys + [mean([r[5] for r in found if r[0] == s]) for s in FOUND]
mx, my = mean(xs2), mean(ys2)
sxy = sum((a - mx) * (b - my) for a, b in zip(xs2, ys2, strict=True))
sxx = sum((a - mx) ** 2 for a in xs2)
syy = sum((b - my) ** 2 for b in ys2)
print(f"20 writers: correlation {sxy / math.sqrt(sxx * syy):.2f}")
