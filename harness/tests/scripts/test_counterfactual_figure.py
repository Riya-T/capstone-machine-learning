"""Unit tests for scripts/counterfactual_figure.py (the Wilson interval, the
per-program difference with its task bootstrap, one interval mark, and which
versions the figure shows), on synthetic labels; plots use the Agg backend
and are written to tmp_path.

Usage:
    uv run pytest tests/scripts/test_counterfactual_figure.py
"""

import sys

import counterfactual_figure as cf
import matplotlib
import pytest

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def test_wilson_matches_the_known_interval_for_5_of_10():
    lo, hi = cf.wilson(5, 10)
    assert lo == pytest.approx(0.2366, abs=1e-4)
    assert hi == pytest.approx(0.7634, abs=1e-4)


def test_wilson_starts_at_zero_for_no_successes():
    lo, hi = cf.wilson(0, 20)
    assert lo == pytest.approx(0.0, abs=1e-12)
    assert 0 < hi < 0.2


def test_wilson_ends_at_one_when_every_trial_succeeds():
    lo, hi = cf.wilson(20, 20)
    assert hi == pytest.approx(1.0, abs=1e-12)
    assert 0.8 < lo < 1


def test_wilson_contains_the_observed_share():
    lo, hi = cf.wilson(2, 152)
    assert lo < 2 / 152 < hi


def labels(diffs_by_task):
    """Programs and scores where each program's copy version scores `diff` above
    its original (mean over two sequences)."""
    labelled, scores = [], {}
    for task, diffs in diffs_by_task.items():
        for i, d in enumerate(diffs):
            c = f"{task}-{i}"
            labelled.append({"task": task, "candidate": c})
            scores[(c, "original")] = {"s1": 1, "s2": 3}
            scores[(c, "copy")] = {"s1": 2 + d, "s2": 2 + d}
    return labelled, scores


def test_diff_of_equal_differences_has_a_zero_width_interval():
    labelled, scores = labels({"t1": [1, 1], "t2": [1]})
    assert cf.diff(labelled, scores, "original", "copy") == (1.0, 1.0, 1.0)


def test_diff_is_the_second_version_minus_the_first():
    labelled, scores = labels({"t1": [1, 1], "t2": [1]})
    assert cf.diff(labelled, scores, "copy", "original") == (-1.0, -1.0, -1.0)


def test_diff_estimate_weights_programs_not_tasks():
    # over programs (1 + 3 + 5) / 3 = 3; over task means it would be 3.5
    labelled, scores = labels({"t1": [1, 3], "t2": [5]})
    est, lo, hi = cf.diff(labelled, scores, "original", "copy")
    assert est == 3.0
    assert lo <= est <= hi


def test_point_draws_the_interval_the_estimate_and_its_label():
    fig, ax = plt.subplots()
    cf.point(ax, 2, 0.5, 0.25, 0.75, "#000000", "5 of 10")
    interval, dot = ax.lines
    assert list(interval.get_xdata()) == [0.25, 0.75]
    assert list(interval.get_ydata()) == [2, 2]
    assert list(dot.get_xdata()) == [0.5]
    assert ax.texts[0].get_text() == "5 of 10"
    assert ax.texts[0].xy == (0.75, 2)
    plt.close(fig)


def fake_load(counts):
    """A copy_counterfactual.load stand-in: `counts` maps a number of versions to
    how many programs have all of them labelled."""

    def load(arms, manifest, extra):
        labelled, scores, steps = [], {}, {}
        for i in range(counts[len(arms)]):
            c = f"c{i}"
            labelled.append({"task": f"t{i % 2}", "candidate": c})
            for j, arm in enumerate(arms):
                scores[(c, arm)] = {"s1": j + i % 3}
                status = "success" if (i + j) % 2 else "failure"
                steps[(c, arm, "s1")] = [{"kind": "undo", "status": status}]
        return labelled, scores, steps

    return load


@pytest.fixture
def drawn(monkeypatch, tmp_path):
    """Run main with a faked load; return the version labels of the saved figure."""
    shown = []

    def save(fig, out, name):
        shown.append([t.get_text() for t in fig.axes[0].get_yticklabels()])
        plt.close(fig)

    monkeypatch.setattr(cf, "save", save)
    monkeypatch.setattr(cf, "SETTER_TRIALS", tmp_path / "setter_trials.jsonl")
    monkeypatch.setattr(sys, "argv", ["counterfactual_figure.py", "--out", str(tmp_path / "f")])

    def run(counts, setter_trials=False):
        monkeypatch.setattr(cf, "load", fake_load(counts))
        if setter_trials:
            (tmp_path / "setter_trials.jsonl").write_text("{}\n")
        with matplotlib.rc_context():
            cf.main()
        return shown[-1]

    return run


def names(arms):
    """The y-axis labels of these versions, top to bottom."""
    return [cf.NAMES[a] for a in arms]


def test_main_shows_four_versions_when_their_labels_are_complete(drawn):
    assert drawn({3: 6, 4: 6, 5: 6}) == names(cf.ARMS4)


def test_main_falls_back_to_three_versions_when_commit_labels_are_incomplete(drawn):
    assert drawn({3: 6, 4: 4, 5: 4}) == names(cf.ARMS3)


def test_main_adds_the_setter_version_when_its_labels_are_complete(drawn):
    assert drawn({3: 6, 4: 6, 5: 6}, setter_trials=True) == names(cf.ARMS5)


def test_main_keeps_four_versions_when_setter_labels_are_incomplete(drawn):
    assert drawn({3: 6, 4: 6, 5: 5}, setter_trials=True) == names(cf.ARMS4)


def test_main_writes_png_and_svg_to_out(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(cf, "load", fake_load({3: 4, 4: 4, 5: 4}))
    monkeypatch.setattr(cf, "SETTER_TRIALS", tmp_path / "none.jsonl")
    monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path / "figures")])
    with matplotlib.rc_context():
        cf.main()
    names_out = sorted(p.name for p in (tmp_path / "figures").iterdir())
    assert names_out == ["counterfactual_versions.png", "counterfactual_versions.svg"]
    assert "wrote" in capsys.readouterr().out
