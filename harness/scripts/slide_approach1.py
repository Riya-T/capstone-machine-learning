"""Slide chart for the first approach: no method moved the editing score.

Draws one dot-and-interval row per method on the original testbed's 16
eval tasks (PC runs): the difference from the untrained writer in changes
done before the first failure, with its paired task-bootstrap 95%
interval. The trained writers use the estimate over their three training
seeds (progress report, finding 35); the maintainability prompt has one
run. The numbers are copied from docs/progress_report.md, so the script
reads no store. scripts/slide_approach1_pass.py is its pass-rate companion,
and scripts/slide_all_methods.py repeats these rows next to the history suite.

Writes harness/results/figures/slide_approach1.png and .svg.

Usage (from harness/, with the `plots` extra installed):
    .venv/bin/python scripts/slide_approach1.py
    .venv/bin/python scripts/slide_approach1.py --out /tmp/approach1
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BASELINE = 1.43  # untrained writer, changes done of 3 (for reference; not drawn)

# label, estimate, low, high, highlighted
ROWS = [
    ("Ours: trained on editor feedback", 0.03, -0.06, 0.14, True),
    ("Correctness-only: code that passed tests", 0.04, -0.07, 0.18, False),
    ("Just asked to write clean code", 0.00, -0.10, 0.10, False),
    ("Trained on Radon code-quality score", -0.04, -0.13, 0.04, False),
]

TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
OURS = "#257de0"
OTHER = "#8c8c8c"


def fmt(x: float) -> str:
    """Signed two-decimal number with a typographic minus."""
    return f"{x:+.2f}".replace("-", "−")


def draw(out: Path) -> None:
    """Draw reported DPO-only editing-score differences for the slide.

    `out` is the output path without an extension; the figure is saved as
    out.png and out.svg (creating the folder) and left open.
    """
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(12, 5.6), dpi=200)
    fig.subplots_adjust(left=0.41, right=0.9, top=0.82, bottom=0.17)

    # The first row of ROWS is the top of the chart (y = n - 1). Each row is
    # an interval line, the estimate's dot and its value; the label sits left
    # of the axes (x in axes fraction via the y-axis transform).
    n = len(ROWS)
    for i, (label, est, lo, hi, ours) in enumerate(ROWS):
        y = n - 1 - i
        color = OURS if ours else OTHER
        ax.plot([lo, hi], [y, y], color=color, lw=3, solid_capstyle="round", zorder=2)
        ax.scatter([est], [y], s=150, color=color, edgecolor="white", linewidth=2, zorder=3)
        ax.text(hi + 0.012, y, fmt(est), va="center", ha="left", fontsize=12, color=TEXT_2)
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
    ax.set_xlim(-0.3, 0.3)
    ax.set_ylim(-0.7, n - 0.3)
    ax.set_yticks([])
    ax.set_xticks([-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3])
    ax.set_xticklabels(
        ["−0.3", "−0.2", "−0.1", "0", "+0.1", "+0.2", "+0.3"], fontsize=12, color=TEXT_2
    )
    ax.xaxis.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", length=0, pad=8)

    ax.set_xlabel("Changes completed vs. untrained writer", fontsize=13, color=TEXT, labelpad=12)
    fig.text(0.04, 0.9, "Approach 1 using only DPO", fontsize=22, fontweight="bold", color=TEXT)

    out.parent.mkdir(parents=True, exist_ok=True)
    # with_suffix adds the extension to the bare output name.
    for ext in ("png", "svg"):
        fig.savefig(out.with_suffix(f".{ext}"), facecolor="white")
    print(f"wrote {out}.png and {out}.svg")


def main() -> None:
    """Parse an output path and render the DPO-only result slide."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "results" / "figures" / "slide_approach1",
        help="output path without extension",
    )
    draw(parser.parse_args().out)


if __name__ == "__main__":
    main()
