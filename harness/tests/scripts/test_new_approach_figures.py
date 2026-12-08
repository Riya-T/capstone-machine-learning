"""Unit tests for scripts/new_approach_figures.py (plot helpers, the rows and
labels of each slide figure, and which figures main draws).

Usage:
    uv run pytest tests/scripts/test_new_approach_figures.py
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import new_approach_figures  # noqa: E402
import pytest  # noqa: E402
from matplotlib.text import Annotation  # noqa: E402


@pytest.fixture(autouse=True)
def clean_matplotlib():
    """Undo style()'s rcParams changes and close every figure after each test."""
    with matplotlib.rc_context():
        yield
    plt.close("all")


@pytest.fixture
def saved(monkeypatch):
    """Replace save() with one that records each figure by name, writing nothing."""
    figures = {}

    def record(fig, out, name):
        figures[name] = fig
        plt.close(fig)

    monkeypatch.setattr(new_approach_figures, "save", record)
    return figures


def annotations(ax):
    """The texts of the annotations on ax, in drawing order."""
    return [t.get_text() for t in ax.texts if isinstance(t, Annotation)]


def points(ax):
    """(low, estimate, high) of each forest_point on ax, in drawing order.

    forest_point adds an interval line and then a marker; the last line on
    each axes is the zero line.
    """
    lines = ax.lines[:-1]
    return [
        (interval.get_xdata()[0], marker.get_xdata()[0], interval.get_xdata()[1])
        for interval, marker in zip(lines[::2], lines[1::2], strict=True)
    ]


def top_label(ax):
    """The y tick label of the highest row."""
    ticks = dict(zip(ax.get_yticks(), ax.get_yticklabels(), strict=True))
    return ticks[max(ticks)].get_text()


def test_style_applies_the_palette_and_font_size():
    new_approach_figures.style()

    assert plt.rcParams["axes.facecolor"] == new_approach_figures.SURFACE
    assert plt.rcParams["font.size"] == 10
    assert plt.rcParams["ytick.left"] is False


def test_save_writes_png_and_svg_and_closes_the_figure(tmp_path):
    fig = plt.figure()

    new_approach_figures.save(fig, tmp_path, "chart")

    assert (tmp_path / "chart.png").stat().st_size > 0
    assert (tmp_path / "chart.svg").stat().st_size > 0
    assert not plt.fignum_exists(fig.number)


def test_forest_point_draws_interval_marker_and_label_right_of_the_interval():
    _, ax = plt.subplots()

    new_approach_figures.forest_point(ax, 1, 0.34, 0.17, 0.53, "blue", "+0.34")

    interval, marker = ax.lines
    assert list(interval.get_xdata()) == [0.17, 0.53]
    assert list(interval.get_ydata()) == [1, 1]
    assert list(marker.get_xdata()) == [0.34]
    (label,) = [t for t in ax.texts if isinstance(t, Annotation)]
    assert label.get_text() == "+0.34"
    assert label.xy == (0.53, 1)


def test_history_figure_has_seven_rows_each_inside_its_interval(saved, tmp_path):
    new_approach_figures.history_figure(tmp_path)

    ax = saved["history_editability"].axes[0]
    rows = points(ax)
    assert len(rows) == 7
    assert all(low <= estimate <= high for low, estimate, high in rows)
    assert top_label(ax) == "DPO+NLL, first round (Qwen editor)"


def test_history_figure_labels_every_gain_with_a_plus_sign(saved, tmp_path):
    new_approach_figures.history_figure(tmp_path)

    labels = annotations(saved["history_editability"].axes[0])
    assert labels[:2] == ["+0.34", "+0.54"]
    assert all(label.startswith("+") for label in labels)


def test_partial_credit_figure_labels_signed_estimates(saved, tmp_path):
    new_approach_figures.partial_credit_figure(tmp_path)

    ax = saved["partial_credit"].axes[0]
    assert annotations(ax) == ["-0.01", "+0.05", "+0.04"]
    # every comparison's interval includes zero, as the footnote says
    assert all(low < 0 < high for low, _, high in points(ax))


def test_per_sample_figure_writes_history_per_sample(tmp_path):
    new_approach_figures.per_sample_figure(tmp_path)

    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "history_per_sample.png",
        "history_per_sample.svg",
    ]


def test_final_results_figure_shows_smaller_gains_across_all_samples(saved, tmp_path):
    new_approach_figures.final_results_figure(tmp_path)

    fig = saved["final_results"]
    conditional, per_sample = fig.axes
    assert conditional.get_title(loc="left") == "Among samples that pass"
    assert per_sample.get_title(loc="left") == "Across all generated samples"
    assert len(points(conditional)) == len(points(per_sample)) == 3
    for (_, passing, _), (_, every, _) in zip(points(conditional), points(per_sample), strict=True):
        assert every < passing
    assert fig.get_suptitle() == "Editability gains shrink when failed samples count"


def run_main(monkeypatch, *args):
    """Run main() with the figure functions replaced by recorders."""
    calls = []
    for name in ("history", "partial_credit", "per_sample", "final_results"):
        monkeypatch.setattr(
            new_approach_figures, f"{name}_figure", lambda out, name=name: calls.append(name)
        )
    monkeypatch.setattr(sys, "argv", ["new_approach_figures.py", *args])
    new_approach_figures.main()
    return calls


def test_main_draws_all_but_final_results_by_default(monkeypatch, tmp_path):
    calls = run_main(monkeypatch, "--out", str(tmp_path / "figures"))

    assert calls == ["history", "partial_credit", "per_sample"]
    assert (tmp_path / "figures").is_dir()


def test_main_only_draws_the_selected_figures(monkeypatch, tmp_path):
    calls = run_main(
        monkeypatch, "--only", "final_results", "--only", "history", "--out", str(tmp_path)
    )

    assert calls == ["history", "final_results"]
