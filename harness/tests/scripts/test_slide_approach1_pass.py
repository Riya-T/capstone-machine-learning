"""Unit tests for scripts/slide_approach1_pass.py (number formatting, the
transcribed pass rates, the drawn slide's rows, labels and files, and main).

Usage:
    uv run pytest tests/scripts/test_slide_approach1_pass.py
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pytest  # noqa: E402
import slide_approach1_pass  # noqa: E402

UNTRAINED = 58  # the untrained writer's pass rate, in the header and the x label


@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    """Draw the slide once into a new folder; yield (axes, output path)."""
    out = tmp_path_factory.mktemp("slide") / "nested" / "approach1_pass"
    with matplotlib.rc_context():
        slide_approach1_pass.draw(out)
        fig = plt.gcf()
        yield fig.axes[0], out
    plt.close(fig)


def test_fmt_signs_whole_numbers_with_a_typographic_minus():
    assert slide_approach1_pass.fmt(6) == "+6"
    assert slide_approach1_pass.fmt(-8) == "−8"


def test_fmt_accepts_only_whole_numbers():
    with pytest.raises(ValueError):
        slide_approach1_pass.fmt(1.5)


def test_each_difference_is_the_pass_rate_minus_the_untrained_rate():
    for _, rate, est, lo, hi, _ in slide_approach1_pass.ROWS:
        assert est == rate - UNTRAINED
        assert lo <= est <= hi


def test_draw_writes_png_and_svg_creating_the_folder(drawn):
    _, out = drawn

    assert out.with_suffix(".png").stat().st_size > 0
    assert out.with_suffix(".svg").stat().st_size > 0


def test_draw_puts_the_rows_top_to_bottom_in_table_order(drawn):
    ax, _ = drawn

    offsets = [tuple(c.get_offsets()[0]) for c in ax.collections]
    assert offsets == [(6, 3), (8, 2), (2, 1), (-8, 0)]
    assert len(ax.lines) == len(slide_approach1_pass.ROWS) + 1  # and the zero line


def test_draw_labels_each_row_with_its_rate_and_difference(drawn):
    ax, _ = drawn

    texts = {t.get_text(): t for t in ax.texts}
    assert {"64%  (+6)", "66%  (+8)", "60%  (+2)", "50%  (−8)"} <= texts.keys()
    assert texts["Ours: trained on editor feedback"].get_fontweight() == "bold"


def test_draw_zero_tick_reads_0_not_plus_0(drawn):
    ax, _ = drawn

    assert [t.get_text() for t in ax.get_xticklabels()] == [
        "−20",
        "−10",
        "0",
        "+10",
        "+20",
    ]


def test_draw_x_label_names_the_untrained_rate(drawn):
    ax, _ = drawn

    assert f"({UNTRAINED}%)" in ax.get_xlabel()


def test_main_passes_out_to_draw(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(slide_approach1_pass, "draw", seen.append)
    monkeypatch.setattr(sys, "argv", ["slide_approach1_pass.py", "--out", str(tmp_path / "x")])

    slide_approach1_pass.main()

    assert seen == [tmp_path / "x"]


def test_main_defaults_to_results_figures(monkeypatch):
    seen = []
    monkeypatch.setattr(slide_approach1_pass, "draw", seen.append)
    monkeypatch.setattr(sys, "argv", ["slide_approach1_pass.py"])

    slide_approach1_pass.main()

    assert seen[0].parts[-3:] == ("results", "figures", "slide_approach1_pass")
