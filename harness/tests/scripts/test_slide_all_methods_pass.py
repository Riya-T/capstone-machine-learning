"""Unit tests for scripts/slide_all_methods_pass.py (number formatting, the
transcribed pass rates, the drawn slide's rows, labels and files, and main).

Usage:
    uv run pytest tests/scripts/test_slide_all_methods_pass.py
"""

import re
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pytest  # noqa: E402
import slide_all_methods_pass  # noqa: E402
import slide_approach1_pass  # noqa: E402

ROWS = [row for _, rows in slide_all_methods_pass.GROUPS for row in rows]


@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    """Draw the slide once into a new folder; yield (axes, output path)."""
    out = tmp_path_factory.mktemp("slide") / "nested" / "all_methods_pass"
    with matplotlib.rc_context():
        slide_all_methods_pass.draw(out)
        fig = plt.gcf()
        yield fig.axes[0], out
    plt.close(fig)


def test_fmt_signs_whole_numbers_with_a_typographic_minus():
    assert slide_all_methods_pass.fmt(6) == "+6"
    assert slide_all_methods_pass.fmt(-22) == "−22"


def test_fmt_shows_zero_without_a_sign():
    assert slide_all_methods_pass.fmt(0) == "0"


def test_every_estimate_lies_inside_its_interval():
    assert all(lo <= est <= hi for _, _, est, lo, hi, _ in ROWS)


def test_each_difference_is_the_pass_rate_minus_the_groups_untrained_rate():
    for title, rows in slide_all_methods_pass.GROUPS:
        untrained = int(re.search(r"untrained (\d+)%", title).group(1))
        assert [est for _, rate, est, *_ in rows] == [rate - untrained for _, rate, *_ in rows]


def test_original_task_rows_have_the_numbers_of_slide_approach1_pass():
    original = slide_all_methods_pass.GROUPS[0][1]

    assert [row[1:] for row in original] == [row[1:] for row in slide_approach1_pass.ROWS]


def test_draw_writes_png_and_svg_creating_the_folder(drawn):
    _, out = drawn

    assert out.with_suffix(".png").stat().st_size > 0
    assert out.with_suffix(".svg").stat().st_size > 0


def test_draw_draws_one_dot_per_row_at_its_estimate(drawn):
    ax, _ = drawn

    assert [c.get_offsets()[0][0] for c in ax.collections] == [row[2] for row in ROWS]
    assert len(ax.lines) == len(ROWS) + 1  # and the zero line


def test_draw_labels_each_row_with_its_rate_and_difference(drawn):
    ax, _ = drawn

    labels = {t.get_text() for t in ax.texts}
    assert {"64%  (+6)", "50%  (−8)", "42%  (−22)"} <= labels
    assert {"Original tasks · untrained 58%", "History suite · untrained 64%"} <= labels


def test_draw_tick_labels_are_signed_except_zero(drawn):
    ax, _ = drawn

    assert [t.get_text() for t in ax.get_xticklabels()] == ["−40", "−20", "0", "+20"]


def test_main_passes_out_to_draw(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(slide_all_methods_pass, "draw", seen.append)
    monkeypatch.setattr(sys, "argv", ["slide_all_methods_pass.py", "--out", str(tmp_path / "x")])

    slide_all_methods_pass.main()

    assert seen == [tmp_path / "x"]


def test_main_defaults_to_results_figures(monkeypatch):
    seen = []
    monkeypatch.setattr(slide_all_methods_pass, "draw", seen.append)
    monkeypatch.setattr(sys, "argv", ["slide_all_methods_pass.py"])

    slide_all_methods_pass.main()

    assert seen[0].parts[-3:] == ("results", "figures", "slide_all_methods_pass")
