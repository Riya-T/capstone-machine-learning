"""Figure: the same train-task programs in up to four versions, edited by the
same editor with the same seeds (counterfactual_pairs.py, copy_counterfactual.py,
commit_counterfactual.py). Left: undo works, when reached (Wilson 95%
interval). Right: mean changes before the first failure, minus the original
version's, program by program (95% bootstrap over tasks, as in the reports).

Computed from harness/results/counterfactual/*.jsonl (via copy_counterfactual.load),
with the most versions whose labels are complete. Writes
counterfactual_versions.png and .svg to --out (default ../results/figures).

Usage (from harness/scripts, inside WSL):
    PYTHONPATH=. ../.venv/bin/python counterfactual_figure.py
    PYTHONPATH=. ../.venv/bin/python counterfactual_figure.py --out /tmp/figures
"""

import argparse
import math
import random
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from commit_counterfactual import ARMS as ARMS4  # noqa: E402
from commit_counterfactual import MANIFEST as COMMIT_MANIFEST  # noqa: E402
from commit_counterfactual import SETTER_ARMS as ARMS5  # noqa: E402
from commit_counterfactual import SETTER_MANIFEST, SETTER_TRIALS  # noqa: E402
from commit_counterfactual import TRIALS as COMMIT_TRIALS  # noqa: E402
from copy_counterfactual import ARMS as ARMS3  # noqa: E402
from copy_counterfactual import MANIFEST as COPY_MANIFEST  # noqa: E402
from copy_counterfactual import TRIALS as COPY_TRIALS  # noqa: E402
from copy_counterfactual import load, undo_counts  # noqa: E402
from counterfactual_pairs import SEED  # noqa: E402
from nesting_probe import mean  # noqa: E402
from new_approach_figures import BLUE, GRAY, GRID, INK, MUTED, SURFACE, save, style  # noqa: E402

# y-axis label of each version (arm)
NAMES = {
    "original": "Original",
    "rewritten": "Inlined, state private",
    "copy": "Copy-on-write",
    "commit": "Copy-on-write, one commit point",
    "setter": "The same, the method named _set_state",
}


def wilson(k: int, n: int) -> tuple[float, float]:
    """Return the Wilson score 95% interval (low, high) for k successes in n trials."""
    z = 1.96
    # c is the interval's centre, h its half-width
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def diff(labelled, scores, a, b) -> tuple[float, float, float]:
    """b - a per program; mean, and 95% bootstrap over tasks (as compare())."""
    by_task = defaultdict(list)
    for m in labelled:
        c = m["candidate"]
        by_task[m["task"]].append(
            mean(list(scores[(c, b)].values())) - mean(list(scores[(c, a)].values()))
        )
    ts = list(by_task.values())
    rng = random.Random(SEED)
    # resample whole tasks; boots[500] and boots[19499] are the 2.5% and 97.5% points
    boots = sorted(
        mean([x for t in (ts[rng.randrange(len(ts))] for _ in ts) for x in t]) for _ in range(20000)
    )
    return mean([x for t in ts for x in t]), boots[500], boots[19499]


def point(ax, y, est, lo, hi, color, text) -> None:
    """Draw one interval line with its estimate dot at height y, labelled right of it."""
    ax.plot([lo, hi], [y, y], color=color, linewidth=2.5, solid_capstyle="round", zorder=2)
    ax.plot(
        [est],
        [y],
        marker="o",
        markersize=8,
        color=color,
        markeredgecolor=SURFACE,
        markeredgewidth=1.5,
        linestyle="none",
        zorder=3,
    )
    ax.annotate(text, (hi, y), xytext=(7, 0), textcoords="offset points", va="center",
                color=MUTED, fontsize=9)  # fmt: skip


def main() -> None:
    """Load the most complete set of versions, draw both panels and save the figure."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=Path("../results/figures"))
    args = parser.parse_args()
    # the most versions whose labels are complete (the setter name control
    # last, then the commit point, else the first three)
    arms = ARMS4
    labelled, scores, steps = load(ARMS4, COMMIT_MANIFEST, (COPY_TRIALS, COMMIT_TRIALS))
    if len(labelled) < len(load(ARMS3, COPY_MANIFEST, (COPY_TRIALS,))[0]):
        arms, (labelled, scores, steps) = ARMS3, load(ARMS3, COPY_MANIFEST, (COPY_TRIALS,))
    elif SETTER_TRIALS.exists():
        five = load(ARMS5, SETTER_MANIFEST, (COPY_TRIALS, COMMIT_TRIALS, SETTER_TRIALS))
        if len(five[0]) == len(labelled):
            arms, (labelled, scores, steps) = ARMS5, five
    style()
    fig, (undo_ax, diff_ax) = plt.subplots(
        1, 2, figsize=(10.5, 0.62 * len(arms) + 1.6), sharey=True,
        gridspec_kw={"wspace": 0.12, "width_ratios": [1, 1.15]},
    )  # fmt: skip
    ys = list(range(len(arms)))[::-1]  # the first version at the top
    undo_hi, diff_hi = 0.0, 0.0  # widest interval ends, for the x limits
    for y, arm in zip(ys, arms, strict=True):
        color = GRAY if arm == "original" else BLUE
        k, n = undo_counts(labelled, steps, arm)
        lo, hi = wilson(k, n)
        undo_hi = max(undo_hi, hi)
        point(undo_ax, y, k / n, lo, hi, color, f"{k} of {n}")
        if arm == "original":
            diff_ax.plot([0], [y], marker="o", markersize=8, color=GRAY, linestyle="none",
                         markeredgecolor=SURFACE, markeredgewidth=1.5, zorder=3)  # fmt: skip
            diff_ax.annotate("reference", (0, y), xytext=(9, 0), textcoords="offset points",
                             va="center", color=MUTED, fontsize=9)  # fmt: skip
        else:
            est, lo, hi = diff(labelled, scores, "original", arm)
            diff_hi = max(diff_hi, hi)
            point(diff_ax, y, est, lo, hi, color, f"{est:+.2f}")
    undo_ax.set_yticks(ys, [NAMES[a] for a in arms])
    undo_ax.set_ylim(-0.6, len(arms) - 0.4)
    # room right of the widest interval for its label
    undo_ax.set_xlim(0, min(1.0, undo_hi + 0.2))
    undo_ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    undo_ax.set_xlabel("Undo works, when the sequence reaches it")
    diff_ax.axvline(0, color=GRID, linewidth=1.2, zorder=1)
    diff_ax.set_xlim(-0.15, diff_hi + 0.3)
    diff_ax.set_xlabel("Changes before the first failure, minus the original's")
    n_tasks = len({m["task"] for m in labelled})
    fig.suptitle(
        f"The same {len(labelled)} programs, rewritten: the design changes what the editor can do",
        x=0.02, ha="left", fontsize=12.5, fontweight="bold", color=INK,
    )  # fmt: skip
    fig.text(
        0.02, -0.04,
        f"Base writer's passing programs on {n_tasks} train tasks; 14B editor, the same seed for "
        "every version of a sequence. Intervals: Wilson (left), bootstrap over tasks (right).",
        color=MUTED, fontsize=8.5,
    )  # fmt: skip
    fig.subplots_adjust(left=0.24, right=0.95, top=0.82, bottom=0.2)
    args.out.mkdir(parents=True, exist_ok=True)
    save(fig, args.out, "counterfactual_versions")


if __name__ == "__main__":
    main()
