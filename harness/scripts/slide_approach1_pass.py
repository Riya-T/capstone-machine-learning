"""Slide chart for the first approach: how often each writer's programs work.

Draws one dot-and-interval row per method on the original testbed's 16
eval tasks: the difference from the untrained writer (58%) in the share of
writer samples that pass the initial checks, in percentage points, with
its paired task-bootstrap 95% interval. Each method has one run (training
seed 42). Ours and correctness-only fine-tuning get the same boost, so it
comes from training on working programs, not from the editor's
preferences. The numbers are copied from docs/progress_report.md (finding
4) and harness/results/{radon,maintainability_prompt}_eval.md, so the
script reads no store. Same style as scripts/slide_approach1.py, and
scripts/slide_all_methods_pass.py repeats these rows next to the history
suite.

Writes harness/results/figures/slide_approach1_pass.png and .svg.

Usage (from harness/, with the `plots` extra installed):
    .venv/bin/python scripts/slide_approach1_pass.py
    .venv/bin/python scripts/slide_approach1_pass.py --out /tmp/approach1_pass
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# label, pass rate %, difference vs. untrained (pts), low, high, highlighted
ROWS = [
    ("Ours: trained on editor feedback", 64, 6, 2, 12, True),
    ("Correctness-only: code that passed tests", 66, 8, 1, 15, False),
    ("Just asked to write clean code", 60, 2, -3, 8, False),
    ("Trained on Radon code-quality score", 50, -8, -18, 1, False),
]

TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
OURS = "#257de0"
OTHER = "#8c8c8c"


def fmt(x: float) -> str:
    """Signed whole number with a typographic minus (x must be an int)."""
    return f"{x:+d}".replace("-", "−")


def draw(out: Path) -> None:
    """Draw initial base-task pass-rate differences for the DPO-only approach.

    `out` is the output path without an extension; the figure is saved as
    out.png and out.svg (creating the folder) and left open.
    """
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(12, 5.6), dpi=200)
    fig.subplots_adjust(left=0.41, right=0.9, top=0.82, bottom=0.17)

    # The first row of ROWS is the top of the chart (y = n - 1). Each row is
    # an interval line, the estimate's dot and "rate%  (difference)"; the
    # label sits left of the axes (x in axes fraction via the y-axis transform).
    n = len(ROWS)
    for i, (label, rate, est, lo, hi, ours) in enumerate(ROWS):
        y = n - 1 - i
        color = OURS if ours else OTHER
        ax.plot([lo, hi], [y, y], color=color, lw=3, solid_capstyle="round", zorder=2)
        ax.scatter([est], [y], s=150, color=color, edgecolor="white", linewidth=2, zorder=3)
        ax.text(
            hi + 0.8, y, f"{rate}%  ({fmt(est)})", va="center", ha="left", fontsize=12, color=TEXT_2
        )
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

    ax.axvline(0, color="#4d4d4d", lw=1.5, zorder=1)  # the untrained writer
    ax.set_xlim(-20, 20)
    ax.set_ylim(-0.7, n - 0.3)
    ax.set_yticks([])
    ticks = [-20, -10, 0, 10, 20]
    ax.set_xticks(ticks)
    # fmt(0) would read "+0", so the zero tick is a plain "0".
    ax.set_xticklabels([fmt(t) if t else "0" for t in ticks], fontsize=12, color=TEXT_2)
    ax.xaxis.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", length=0, pad=8)

    ax.set_xlabel(
        "Programs passing base task tests vs. untrained writer (58%), points",
        fontsize=13,
        color=TEXT,
        labelpad=12,
    )
    fig.text(
        0.04,
        0.9,
        "Approach 1: writer programs that pass the base task tests",
        fontsize=22,
        fontweight="bold",
        color=TEXT,
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    # with_suffix adds the extension to the bare output name.
    for ext in ("png", "svg"):
        fig.savefig(out.with_suffix(f".{ext}"), facecolor="white")
    print(f"wrote {out}.png and {out}.svg")


def main() -> None:
    """Parse an output path and render the DPO-only pass-rate slide."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "results"
        / "figures"
        / "slide_approach1_pass",
        help="output path without extension",
    )
    draw(parser.parse_args().out)


if __name__ == "__main__":
    main()
