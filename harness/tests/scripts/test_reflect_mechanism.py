"""Unit tests for scripts/reflect_mechanism.py (shares, the per-writer and
design tables, the share-score line and the writer list of main), on
synthetic trial rows in place of the store.

Usage:
    uv run pytest tests/scripts/test_reflect_mechanism.py
"""

import sys

import pytest
import reflect_mechanism as rm


def trial(suffix="_w", nested=False, undo=None, score=0, private=True, task="t1"):
    """One trial row in nesting_probe.trial_rows's tuple layout."""
    return (suffix, task, "plain", nested, undo, score, private)


def test_share_counts_only_not_nested_all_private_trials():
    sel = [
        trial(private=True),
        trial(private=False),
        trial(private=None),  # no state attributes: not private
        trial(nested=True, private=True),
    ]
    assert rm.share(sel) == 0.25


def test_row_prints_shares_undo_and_mean_score(capsys):
    sel = [
        trial(nested=True, undo=True, score=2),
        trial(private=True, undo=False, score=1),
        trial(private=False, undo=None, score=3),
        trial(private=True, undo=True, score=2),
    ]
    rm.row("w", sel)
    assert capsys.readouterr().out == "| w | 4 | 25% | 50% | 25% | 2 of 3 | 2.00 |\n"


def test_writer_table_lists_base_each_writer_and_all_found(capsys):
    found = [trial("_a", score=1), trial("_b", score=3), trial("_b", score=1)]
    rm.writer_table([trial("", score=2)], found, ["_a", "_b"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("| Writer | Trials | Nested |")
    assert lines[1] == "|---|---:|---:|---:|---:|---:|---:|"
    assert [line.split(" | ")[0:2] for line in lines[2:]] == [
        ["| base", "1"],
        ["| _a", "1"],
        ["| _b", "2"],
        ["| found, all 3", "3"],
    ]


def test_design_table_leaves_out_empty_cells_and_programs_without_state(capsys):
    found = [
        trial(nested=False, private=True, undo=True, score=4),
        trial(nested=False, private=True, undo=False, score=2),
        trial(nested=True, private=False, undo=None, score=1),
        trial(nested=False, private=None, score=5),  # in no cell
    ]
    rm.design_table(found)
    lines = capsys.readouterr().out.splitlines()
    assert lines[2:] == [
        "| found | no | all private | 2 | 1 of 2 | 3.00 |",
        "| found | yes | some public | 1 | 0 of 0 | 1.00 |",
    ]


def test_moments_returns_means_and_centred_sums():
    assert rm.moments([1, 2, 3], [2, 4, 6]) == (2, 4, 4, 2, 8)


def test_writer_points_gives_one_point_per_writer_in_sorted_order():
    rows = [
        trial("_b", private=True, score=4),
        trial("_a", private=False, score=1),
        trial("_a", private=True, score=3),
    ]
    assert rm.writer_points(rows) == ([0.5, 1.0], [2.0, 4.0])


def test_prediction_lines_fit_and_predict_on_an_exact_line(capsys):
    # writers whose mean score is exactly 1 + 2 * share
    everyone = [trial("_e1", private=False, score=1), trial("_e2", private=True, score=3)]
    everyone += [trial("_e3", private=True, score=3), trial("_e3", private=False, score=1)]
    found = [trial("_n", private=True, score=3), trial("_n", private=False, score=1)]
    rm.prediction_lines(everyone, found, ["_n"])
    assert capsys.readouterr().out.splitlines() == [
        "17 writers: correlation 1.00, score = 1.00 + 2.00 * share",
        "_n: share 50%, predicted 2.00, actual 2.00",
        "20 writers: correlation 1.00",
    ]


@pytest.fixture
def fake_rows(monkeypatch):
    """Replace the store with two earlier writers and record which suffixes are read."""
    calls = []

    def trial_rows(suffixes):
        calls.append(list(suffixes))
        rows = []
        for suf in suffixes:
            k = len(suf)  # writers differ in share and score, so the line fit is defined
            rows += [trial(suf, private=True, score=1 + k), trial(suf, private=False, score=k)]
            rows += [trial(suf, private=True, score=k)] * k
        return rows

    monkeypatch.setattr(rm, "trial_rows", trial_rows)
    monkeypatch.setattr(rm, "WRITERS", {"base": [""], "other": ["_o"]})
    return calls


def test_main_reads_every_earlier_group_then_the_default_found_writers(fake_rows, capsys):
    rm.main([])
    assert fake_rows == [[""], ["_o"], rm.FOUND]
    assert "| _hist2_rpo_d_reflect_s44 |" in capsys.readouterr().out


def test_main_uses_the_suffixes_given(fake_rows, capsys):
    rm.main(["_x", "_y"])
    out = capsys.readouterr().out
    assert fake_rows[-1] == ["_x", "_y"]
    assert "_x: share" in out and "_y: share" in out
    assert "_hist2_rpo_d_reflect" not in out


def test_main_reads_the_suffixes_from_the_command_line_by_default(fake_rows, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["reflect_mechanism.py", "_z"])
    rm.main()
    assert fake_rows[-1] == ["_z"]
    capsys.readouterr()


def test_main_prints_the_three_parts_separated_by_blank_lines(fake_rows, capsys):
    rm.main(["_x"])
    lines = capsys.readouterr().out.splitlines()
    blank = [i for i, line in enumerate(lines) if not line]
    assert len(blank) == 2
    assert lines[blank[0] + 1].startswith("| Found writers |")
    assert lines[blank[1] + 1].startswith("17 writers: correlation")
    assert lines[-1].startswith("20 writers: correlation")
