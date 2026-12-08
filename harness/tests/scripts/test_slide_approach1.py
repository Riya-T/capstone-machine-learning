"""Unit tests for scripts/slide_approach1.py (number formatting, the
transcribed rows, the drawn slide's rows, labels and files, and main's --out).

Usage:
    uv run pytest tests/scripts/test_slide_approach1.py
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pytest  # noqa: E402
import slide_approach1  # noqa: E402


@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    """Draw the slide once into a new folder; yield (axes, output path)."""
    out = tmp_path_factory.mktemp("slide") / "nested" / "approach1"
    with matplotlib.rc_context():
        slide_approach1.draw(out)
        fig = plt.gcf()
        yield fig.axes[0], out
    plt.close(fig)


def test_fmt_signs_values_with_a_typographic_minus():
    assert slide_approach1.fmt(0.03) == "+0.03"
    assert slide_approach1.fmt(-0.04) == "−0.04"


def test_fmt_shows_zero_as_plus_zero():
    assert slide_approach1.fmt(0.0) == "+0.00"


def test_every_estimate_lies_inside_its_interval():
    assert all(lo <= est <= hi for _, est, lo, hi, _ in slide_approach1.ROWS)


def test_only_the_first_row_is_highlighted():
    assert [ours for *_, ours in slide_approach1.ROWS] == [True, False, False, False]


def test_draw_writes_png_and_svg_creating_the_folder(drawn):
    _, out = drawn

    assert out.with_suffix(".png").stat().st_size > 0
    assert out.with_suffix(".svg").stat().st_size > 0


def test_draw_puts_the_rows_top_to_bottom_in_table_order(drawn):
    ax, _ = drawn

    offsets = [tuple(c.get_offsets()[0]) for c in ax.collections]
    assert offsets == [(0.03, 3), (0.04, 2), (0.0, 1), (-0.04, 0)]
    assert len(ax.lines) == len(slide_approach1.ROWS) + 1  # and the zero line


def test_draw_labels_rows_and_bolds_ours(drawn):
    ax, _ = drawn

    texts = {t.get_text(): t for t in ax.texts}
    assert texts["Ours: trained on editor feedback"].get_fontweight() == "bold"
    assert texts["Just asked to write clean code"].get_fontweight() == "normal"
    assert {"+0.03", "+0.04", "+0.00", "−0.04"} <= texts.keys()


def test_draw_tick_labels_run_from_minus_to_plus_0_3(drawn):
    ax, _ = drawn

    labels = [t.get_text() for t in ax.get_xticklabels()]
    assert labels[0] == "−0.3"
    assert labels[3] == "0"
    assert labels[-1] == "+0.3"


def test_main_passes_out_to_draw(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(slide_approach1, "draw", seen.append)
    monkeypatch.setattr(sys, "argv", ["slide_approach1.py", "--out", str(tmp_path / "x")])

    slide_approach1.main()

    assert seen == [tmp_path / "x"]


def test_main_defaults_to_results_figures(monkeypatch):
    seen = []
    monkeypatch.setattr(slide_approach1, "draw", seen.append)
    monkeypatch.setattr(sys, "argv", ["slide_approach1.py"])

    slide_approach1.main()

    assert seen[0].parts[-3:] == ("results", "figures", "slide_approach1")
