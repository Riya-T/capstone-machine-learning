"""Slide chart: every baseline and ours, changes completed vs. the untrained writer.

One dot-and-interval row per writer, in two groups: the original testbed's
16 eval tasks and the history suite's 10 eval tasks. Each row is the
difference from the untrained writer on the same task set in changes done
before the first failure, with its paired task-bootstrap 95% interval, so
the untrained writer is the zero line in both groups.

- Original tasks: the trained writers are the estimate over their three
  training seeds (progress report, finding 35); the maintainability prompt
  has one run. Same numbers as scripts/slide_approach1.py.
- History suite: ours is the two-round DPO+NLL writer over three seeds;
  the correctness-only control has one seed (docs/final_results.md,
  progress report finding 27). The worked-example prompt is left out on
  purpose (it scores +0.56, +0.37 to +0.75, finding 29; see
  scripts/slide_tradeoff.py). The maintainability prompt ran on
  the Nexus cluster and the untrained writer on the PC
  (results/hist2_maintain_nexus.md); its interval is a paired task
  bootstrap (20,000 resamples) over the 9 tasks both have, from the
  per-task means in that file and results/hist2_eval.md, so it includes
  the machine difference.

The numbers are copied from those documents, so the script reads no store.
The layout is that of scripts/slide_approach1.py with a heading per group;
scripts/slide_all_methods_pass.py is its pass-rate companion.

Writes harness/results/figures/slide_all_methods.png and .svg.

Usage (from harness/, with the `plots` extra installed):
    .venv/bin/python scripts/slide_all_methods.py
    .venv/bin/python scripts/slide_all_methods.py --out /tmp/all_methods
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# (group title, rows); row = label, estimate, low, high, highlighted
GROUPS = [
    (
        "Original tasks",
        [
            ("Ours: DPO on editor feedback", 0.03, -0.06, 0.14, True),
            ("Correctness-only", 0.04, -0.07, 0.18, False),
            ("Maintainability prompt", 0.00, -0.10, 0.10, False),
            ("Static ranking (Radon)", -0.04, -0.13, 0.04, False),
        ],
    ),
    (
        "History suite",
        [
            ("Ours: DPO + NLL on editor feedback", 0.54, 0.32, 0.77, True),
            ("Correctness-only", 0.02, -0.03, 0.06, False),
            ("Maintainability prompt", -0.004, -0.07, 0.09, False),
        ],
    ),
]

TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
OURS = "#257de0"
OTHER = "#8c8c8c"


def fmt(x: float) -> str:
    """Signed two-decimal number with a typographic minus ("+0.00" for zero)."""
    if round(x, 2) == 0:
        return "+0.00"
    return f"{x:+.2f}".replace("-", "−")


def draw(out: Path) -> None:
    """Draw the slide's comparison of trained writers and baselines.

    `out` is the output path without an extension; the figure is saved as
    out.png and out.svg (creating the folder) and left open.
    """
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(12, 6.4), dpi=200)
    fig.subplots_adjust(left=0.37, right=0.92, top=0.85, bottom=0.14)

    # Rows go downward from y = 0: each group's heading, then its rows.
    # Headings and row labels sit left of the axes (x in axes fraction via
    # the y-axis transform), so the y-axis itself has no ticks.
    y = 0.0
    for g, (title, rows) in enumerate(GROUPS):
        if g:
            y -= 0.6  # gap between groups
        ax.text(
            -0.03,
            y,
            title,
            va="center",
            ha="right",
            fontsize=15,
            fontweight="bold",
            color=TEXT_2,
            transform=ax.get_yaxis_transform(),
        )
        y -= 1
        for label, est, lo, hi, ours in rows:
            # The interval line, the estimate's dot and its value to the right.
            color = OURS if ours else OTHER
            ax.plot([lo, hi], [y, y], color=color, lw=3, solid_capstyle="round", zorder=2)
            ax.scatter([est], [y], s=150, color=color, edgecolor="white", linewidth=2, zorder=3)
            ax.text(hi + 0.02, y, fmt(est), va="center", ha="left", fontsize=12, color=TEXT_2)
            ax.text(
                -0.03,
                y,
                label,
                va="center",
                ha="right",
                fontsize=14,
                color=TEXT,
                fontweight="bold" if ours else "normal",
                transform=ax.get_yaxis_transform(),
            )
            y -= 1

    ax.axvline(0, color="#4d4d4d", lw=1.5, zorder=1)  # the untrained writer
    ax.set_xlim(-0.2, 0.9)
    ax.set_ylim(y + 0.4, 0.5)
    ax.set_yticks([])
    ticks = [-0.2, 0, 0.2, 0.4, 0.6, 0.8]
    ax.set_xticks(ticks)
    # Signed tick labels, except a plain "0" at the untrained writer.
    ax.set_xticklabels([fmt(t) if t else "0" for t in ticks], fontsize=12, color=TEXT_2)
    ax.xaxis.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", length=0, pad=8)

    ax.set_xlabel("Changes completed vs. untrained writer", fontsize=13, color=TEXT, labelpad=12)
    fig.text(
        0.04, 0.92, "Our Trained Writer vs. Baselines", fontsize=22, fontweight="bold", color=TEXT
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    # with_suffix adds the extension to the bare output name.
    for ext in ("png", "svg"):
        fig.savefig(out.with_suffix(f".{ext}"), facecolor="white")
    print(f"wrote {out}.png and {out}.svg")


def main() -> None:
    """Parse an output path and render the all-methods slide figure."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "results" / "figures" / "slide_all_methods",
        help="output path without extension",
    )
    draw(parser.parse_args().out)


if __name__ == "__main__":
    main()
