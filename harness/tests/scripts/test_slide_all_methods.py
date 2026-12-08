"""Unit tests for scripts/slide_all_methods.py (number formatting, the
transcribed rows, the drawn slide's rows, labels and files, and main's --out).

Usage:
    uv run pytest tests/scripts/test_slide_all_methods.py
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pytest  # noqa: E402
import slide_all_methods  # noqa: E402
import slide_approach1  # noqa: E402

ROWS = [row for _, rows in slide_all_methods.GROUPS for row in rows]


@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    """Draw the slide once into a new folder; yield (axes, output path)."""
    out = tmp_path_factory.mktemp("slide") / "nested" / "all_methods"
    with matplotlib.rc_context():
        slide_all_methods.draw(out)
        fig = plt.gcf()
        yield fig.axes[0], out
    plt.close(fig)


def texts(ax):
    """{text: Text artist} of every text drawn on ax."""
    return {t.get_text(): t for t in ax.texts}


def test_fmt_signs_values_with_a_typographic_minus():
    assert slide_all_methods.fmt(0.54) == "+0.54"
    assert slide_all_methods.fmt(-0.04) == "−0.04"


def test_fmt_shows_values_that_round_to_zero_as_plus_zero():
    assert slide_all_methods.fmt(-0.004) == "+0.00"
    assert slide_all_methods.fmt(0) == "+0.00"


def test_every_estimate_lies_inside_its_interval():
    assert all(lo <= est <= hi for _, est, lo, hi, _ in ROWS)


def test_ours_is_the_first_and_only_highlighted_row_of_each_group():
    for _, rows in slide_all_methods.GROUPS:
        assert [ours for *_, ours in rows] == [True] + [False] * (len(rows) - 1)


def test_original_task_rows_have_the_numbers_of_slide_approach1():
    original = slide_all_methods.GROUPS[0][1]

    assert [row[1:] for row in original] == [row[1:] for row in slide_approach1.ROWS]


def test_draw_writes_png_and_svg_creating_the_folder(drawn):
    _, out = drawn

    assert out.with_suffix(".png").stat().st_size > 0
    assert out.with_suffix(".svg").stat().st_size > 0


def test_draw_draws_one_dot_and_one_interval_per_row(drawn):
    ax, _ = drawn

    assert len(ax.collections) == len(ROWS)
    assert len(ax.lines) == len(ROWS) + 1  # and the zero line


def test_draw_places_the_groups_top_to_bottom_with_a_gap(drawn):
    ax, _ = drawn

    ys = [c.get_offsets()[0][1] for c in ax.collections]
    assert ys == pytest.approx([-1, -2, -3, -4, -6.6, -7.6, -8.6])
    assert texts(ax)["History suite"].get_position()[1] == pytest.approx(-5.6)


def test_draw_labels_rows_and_bolds_ours(drawn):
    ax, _ = drawn

    drawn_texts = texts(ax)
    assert drawn_texts["Ours: DPO on editor feedback"].get_fontweight() == "bold"
    assert drawn_texts["Static ranking (Radon)"].get_fontweight() == "normal"
    assert {"+0.03", "−0.04", "+0.54"} <= drawn_texts.keys()


def test_draw_tick_labels_are_signed_except_zero(drawn):
    ax, _ = drawn

    assert [t.get_text() for t in ax.get_xticklabels()] == [
        "−0.20",
        "0",
        "+0.20",
        "+0.40",
        "+0.60",
        "+0.80",
    ]


def test_main_passes_out_to_draw(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(slide_all_methods, "draw", seen.append)
    monkeypatch.setattr(sys, "argv", ["slide_all_methods.py", "--out", str(tmp_path / "x")])

    slide_all_methods.main()

    assert seen == [tmp_path / "x"]


def test_main_defaults_to_results_figures(monkeypatch):
    seen = []
    monkeypatch.setattr(slide_all_methods, "draw", seen.append)
    monkeypatch.setattr(sys, "argv", ["slide_all_methods.py"])

    slide_all_methods.main()

    (out,) = seen
    assert isinstance(out, Path)
    assert out.parts[-3:] == ("results", "figures", "slide_all_methods")
