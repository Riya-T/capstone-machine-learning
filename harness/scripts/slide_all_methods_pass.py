"""Slide chart: every baseline and ours, programs passing the base task tests.

The companion of scripts/slide_all_methods.py, with the same rows: the
difference from the untrained writer on the same task set in the share of
writer samples that pass the base task tests (the initial checks), in
percentage points, with a paired task-bootstrap 95% interval. The untrained
writer is the zero line in both groups.

- Original tasks (16 eval tasks): one run each (training seed 42 for the
  trained writers), the numbers of scripts/slide_approach1_pass.py
  (docs/progress_report.md finding 4, results/radon_eval.md,
  results/maintainability_prompt_eval.md). Untrained writer: 58%.
- History suite (the 9 eval tasks without recipe_binder; untrained writer
  64%): correctness-only from results/hist2_eval.md (one seed). Ours (two
  rounds of DPO+NLL, each task's mean over seeds 42, 43 and 44) and the
  maintainability prompt (Nexus cluster, unmatched) were bootstrapped from
  the per-task passing counts in results/hist2_eval.md and
  results/hist2_maintain_nexus.md (20,000 resamples).

The numbers are copied from those documents, so the script reads no store.
The layout is that of scripts/slide_all_methods.py; each row's value label
also gives the writer's own pass rate.

Writes harness/results/figures/slide_all_methods_pass.png and .svg.

Usage (from harness/, with the `plots` extra installed):
    .venv/bin/python scripts/slide_all_methods_pass.py
    .venv/bin/python scripts/slide_all_methods_pass.py --out /tmp/all_methods_pass
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# (group title, rows); row = label, pass rate %, estimate, low, high (points), highlighted
GROUPS = [
    (
        "Original tasks · untrained 58%",
        [
            ("Ours: DPO on editor feedback", 64, 6, 2, 12, True),
            ("Correctness-only", 66, 8, 1, 15, False),
            ("Maintainability prompt", 60, 2, -3, 8, False),
            ("Static ranking (Radon)", 50, -8, -18, 1, False),
        ],
    ),
    (
        "History suite · untrained 64%",
        [
            ("Ours: DPO + NLL on editor feedback", 42, -22, -44, 1, True),
            ("Correctness-only", 53, -11, -21, -1, False),
            ("Maintainability prompt", 58, -6, -16, 4, False),
        ],
    ),
]

TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
OURS = "#257de0"
OTHER = "#8c8c8c"


def fmt(x: float) -> str:
    """Signed whole number with a typographic minus ("0" for zero)."""
    if x == 0:
        return "0"
    return f"{x:+d}".replace("-", "−")


def draw(out: Path) -> None:
    """Draw initial base-task pass-rate differences against the baseline.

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
        for label, rate, est, lo, hi, ours in rows:
            # The interval line, the estimate's dot, and "rate%  (difference)".
            color = OURS if ours else OTHER
            ax.plot([lo, hi], [y, y], color=color, lw=3, solid_capstyle="round", zorder=2)
            ax.scatter([est], [y], s=150, color=color, edgecolor="white", linewidth=2, zorder=3)
            ax.text(
                hi + 1.5,
                y,
                f"{rate}%  ({fmt(est)})",
                va="center",
                ha="left",
                fontsize=12,
                color=TEXT_2,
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
            y -= 1

    ax.axvline(0, color="#4d4d4d", lw=1.5, zorder=1)  # the untrained writer
    ax.set_xlim(-50, 25)
    ax.set_ylim(y + 0.4, 0.5)
    ax.set_yticks([])
    ticks = [-40, -20, 0, 20]
    ax.set_xticks(ticks)
    ax.set_xticklabels([fmt(t) for t in ticks], fontsize=12, color=TEXT_2)
    ax.xaxis.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", length=0, pad=8)

    ax.set_xlabel(
        "Programs passing base task tests vs. untrained writer, points",
        fontsize=13,
        color=TEXT,
        labelpad=12,
    )
    fig.text(
        0.04,
        0.92,
        "Passing the Base Task Tests vs. Baselines",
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
    """Parse an output path and render the base-task pass-rate slide."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "results"
        / "figures"
        / "slide_all_methods_pass",
        help="output path without extension",
    )
    draw(parser.parse_args().out)


if __name__ == "__main__":
    main()
