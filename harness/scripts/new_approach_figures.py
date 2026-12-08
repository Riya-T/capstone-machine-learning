"""Slide-ready figures for the history-suite and partial-credit results.

The estimates and intervals are transcribed from the published reports:
`docs/final_report.md` sections 7.3, 7.5, 7.6 and 7.7, and
`harness/results/partial_credit.md`. This script plots those reported
estimates; it does not recompute intervals from the run stores.

Writes a PNG and an SVG of each figure to --out (default results/figures/):

- history: history_editability, the history-suite training gains in
  changes before the first failure, on programs that pass the initial tests.
- partial_credit: partial_credit, the three partial-credit comparisons.
- per_sample: history_per_sample, the second-round writer's gain when
  samples that fail the initial tests count as zero.
- final_results: final_results, the first two side by side (drawn only
  when asked for with --only).

Usage (from harness/, inside WSL; matplotlib is the `plots` extra):
    uv run --extra plots python scripts/new_approach_figures.py
    uv run --extra plots python scripts/new_approach_figures.py --only final_results
    uv run --extra plots python scripts/new_approach_figures.py --out /tmp/figures \
        --only history --only per_sample
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, MUTED = "#0b0b0b", "#52514e"
GRID, SURFACE = "#e3e2de", "#fcfcfb"
BLUE, ORANGE, TEAL, GRAY = "#2a78d6", "#eb6834", "#489c8a", "#8b8a86"


def style() -> None:
    """Apply the shared project palette and typography to all plots."""
    plt.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": MUTED,
            "axes.edgecolor": GRID,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.grid": True,
            "axes.grid.axis": "x",
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": MUTED,
            "ytick.color": INK,
            "ytick.left": False,
            "xtick.major.size": 0,
            "svg.fonttype": "none",
        }
    )


def save(fig, out: Path, name: str) -> None:
    """Save a figure to both PNG and SVG, then close it."""
    for extension in ("png", "svg"):
        fig.savefig(out / f"{name}.{extension}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {out / name}.png and .svg")


def forest_point(ax, y, estimate, low, high, color, label) -> None:
    """Draw a point estimate and interval with a text label.

    Adds two lines to `ax` (the low-high interval, then the estimate's
    marker) and the label as an annotation just right of `high`.
    """
    ax.plot([low, high], [y, y], color=color, linewidth=2.5, solid_capstyle="round")
    ax.plot(
        estimate,
        y,
        marker="o",
        markersize=8,
        color=color,
        markeredgecolor=SURFACE,
        markeredgewidth=1.5,
        zorder=3,
    )
    ax.annotate(
        label,
        (high, y),
        xytext=(7, 0),
        textcoords="offset points",
        va="center",
        color=MUTED,
        fontsize=9,
    )


def history_figure(out: Path) -> None:
    """Plot reported history-suite conditional editability gains."""
    # Mean paired-task differences over three training seeds, except the
    # fresh-collection row, which pools two independent training draws.
    # All rows measure changes before first failure on programs passing
    # initial tests, relative to the original writer.
    rows = [
        ("DPO+NLL, first round (Qwen editor)", 0.34, 0.17, 0.53, BLUE),
        ("DPO+NLL, second round (Qwen editor)", 0.54, 0.32, 0.77, ORANGE),
        ("Fresh collections, pooled (Qwen editor)", 0.15, 0.06, 0.25, TEAL),
        ("All three collections (Qwen editor)", 0.17, 0.12, 0.22, TEAL),
        ("All three + correctness pairs (Qwen editor)", 0.06, 0.01, 0.11, TEAL),
        ("DPO+NLL, first round (Phi-4 editor)", 0.28, 0.20, 0.37, BLUE),
        ("DPO+NLL, second round (Phi-4 editor)", 0.68, 0.40, 1.06, ORANGE),
    ]
    fig, ax = plt.subplots(figsize=(10, 1.2 + 0.55 * len(rows)))
    # y counts down, so the first row of the table is the top of the chart.
    ys = list(range(len(rows)))[::-1]
    for y, (_, estimate, low, high, color) in zip(ys, rows, strict=True):
        forest_point(ax, y, estimate, low, high, color, f"+{estimate:.2f}")
    ax.axvline(0, color=GRAY, linewidth=1.2, zorder=1)  # no difference from the original
    ax.set_yticks(ys, [row[0] for row in rows])
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.set_xlim(-0.1, 1.25)
    ax.set_xlabel("Difference from original writer (changes before first failure)")
    ax.set_title(
        "History-suite training gains on programs that pass initial tests",
        loc="left",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    ax.text(
        0,
        -0.22,
        "Points and lines are reported estimates and paired-task 95% intervals. "
        "Fresh collections use two draws.",
        transform=ax.transAxes,
        color=MUTED,
        fontsize=8.5,
        va="top",
    )
    fig.subplots_adjust(bottom=0.2, left=0.33, right=0.88)
    save(fig, out, "history_editability")


def partial_credit_figure(out: Path) -> None:
    """Plot the reported partial-credit comparisons and their intervals."""
    # Pairwise differences among the untrained, coarse and tie-break
    # writers (label, estimate, low, high, colour).
    rows = [
        ("Tie-break − coarse", -0.01, -0.16, 0.12, ORANGE),
        ("Coarse − untrained", 0.05, -0.06, 0.18, BLUE),
        ("Tie-break − untrained", 0.04, -0.03, 0.10, TEAL),
    ]
    fig, ax = plt.subplots(figsize=(8.5, 2.8))
    ys = list(range(len(rows)))[::-1]
    for y, (_, estimate, low, high, color) in zip(ys, rows, strict=True):
        forest_point(ax, y, estimate, low, high, color, f"{estimate:+.2f}")
    ax.axvline(0, color=GRAY, linewidth=1.2, zorder=1)
    ax.set_yticks(ys, [row[0] for row in rows])
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlim(-0.25, 0.32)
    ax.set_xlabel("Difference in changes before first failure (95% interval)")
    ax.set_title(
        "Partial-credit tie-breaking showed no clear improvement",
        loc="left",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    ax.text(
        0,
        -0.32,
        "Nexus-cluster evaluation; intervals include zero for all comparisons.",
        transform=ax.transAxes,
        color=MUTED,
        fontsize=8.5,
        va="top",
    )
    fig.subplots_adjust(bottom=0.25, left=0.25, right=0.86)
    save(fig, out, "partial_credit")


def per_sample_figure(out: Path) -> None:
    """Plot second-round performance when initially failing samples count as zero."""
    # Differences for the second-round writer versus the prompted writer.
    # Failed initial programs count as zero in the per-sample score.
    rows = [
        ("Qwen editor, 16-sample prompt control", 0.18, 0.02, 0.35, BLUE),
        ("Qwen editor, 32-sample prompt control", 0.17, 0.00, 0.34, BLUE),
        ("Phi-4 editor, prompted control", 0.14, -0.07, 0.32, ORANGE),
    ]
    fig, ax = plt.subplots(figsize=(9, 2.8))
    ys = list(range(len(rows)))[::-1]
    for y, (_, estimate, low, high, color) in zip(ys, rows, strict=True):
        forest_point(ax, y, estimate, low, high, color, f"{estimate:+.2f}")
    ax.axvline(0, color=GRAY, linewidth=1.2, zorder=1)
    ax.set_yticks(ys, [row[0] for row in rows])
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlim(-0.16, 0.46)
    ax.set_xlabel("Per-sample changes before first failure (difference from prompted writer)")
    ax.set_title(
        "Second-round DPO+NLL: performance across all generated samples",
        loc="left",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    ax.text(
        0,
        -0.32,
        "Failed initial programs count as zero. Only the 16-sample Qwen comparison excludes zero.",
        transform=ax.transAxes,
        color=MUTED,
        fontsize=8.5,
        va="top",
    )
    fig.subplots_adjust(bottom=0.25, left=0.37, right=0.86)
    save(fig, out, "history_per_sample")


def final_results_figure(out: Path) -> None:
    """Compare conditional editability gains with all-sample gains."""
    # label, then (estimate, low, high) among passing samples, then
    # (estimate, low, high) over all samples, then the row colour.
    rows = [
        ("DPO+NLL, first round", 0.34, 0.17, 0.53, 0.13, 0.00, 0.28, BLUE),
        ("DPO+NLL, second round", 0.54, 0.32, 0.77, 0.14, -0.01, 0.29, ORANGE),
        ("Fresh collections (2 draws)", 0.15, 0.06, 0.25, 0.02, -0.07, 0.13, TEAL),
    ]
    fig, (conditional_ax, sample_ax) = plt.subplots(
        ncols=2, figsize=(11, 3.8), sharey=True, gridspec_kw={"width_ratios": [1.2, 1]}
    )
    ys = list(range(len(rows)))[::-1]
    for y, row in zip(ys, rows, strict=True):
        (
            label,
            conditional,
            conditional_low,
            conditional_high,
            sample,
            sample_low,
            sample_high,
            color,
        ) = row
        forest_point(
            conditional_ax,
            y,
            conditional,
            conditional_low,
            conditional_high,
            color,
            f"+{conditional:.2f}",
        )
        forest_point(
            sample_ax,
            y,
            sample,
            sample_low,
            sample_high,
            color,
            f"+{sample:.2f}",
        )

    for ax in (conditional_ax, sample_ax):
        ax.axvline(0, color=GRAY, linewidth=1.2, zorder=1)
        ax.set_yticks(ys, [row[0] for row in rows])
        ax.set_ylim(-0.6, len(rows) - 0.4)
    conditional_ax.set_xlim(-0.1, 0.9)
    conditional_ax.set_title("Among samples that pass", loc="left", fontsize=11, fontweight="bold")
    conditional_ax.set_xlabel("Change-score difference vs original")
    sample_ax.set_xlim(-0.12, 0.38)
    sample_ax.set_title("Across all generated samples", loc="left", fontsize=11, fontweight="bold")
    sample_ax.set_xlabel("Per-sample difference vs original")
    fig.suptitle(
        "Editability gains shrink when failed samples count",
        x=0.02,
        ha="left",
        fontsize=13,
        fontweight="bold",
    )
    fig.text(
        0.02,
        0.015,
        "Qwen editor; points and lines are reported estimates and paired-task 95% intervals. "
        "Failed initial programs count as zero in the right panel.",
        color=MUTED,
        fontsize=8.5,
    )
    fig.subplots_adjust(left=0.31, right=0.88, top=0.82, bottom=0.22, wspace=0.28)
    save(fig, out, "final_results")


def main() -> None:
    """Generate selected slide-ready figures from the recorded report values."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=Path("results/figures"))
    parser.add_argument(
        "--only",
        action="append",
        choices=("history", "partial_credit", "per_sample", "final_results"),
        help="generate only the selected figure (repeatable)",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    style()
    # Without --only, every figure but final_results is drawn.
    selected = set(args.only or ("history", "partial_credit", "per_sample"))
    if "history" in selected:
        history_figure(args.out)
    if "partial_credit" in selected:
        partial_credit_figure(args.out)
    if "per_sample" in selected:
        per_sample_figure(args.out)
    if "final_results" in selected:
        final_results_figure(args.out)


if __name__ == "__main__":
    main()
