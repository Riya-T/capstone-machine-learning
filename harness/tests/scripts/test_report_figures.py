"""Unit tests for scripts/report_figures.py (plot helpers, paired differences,
variance shares, implicit-reward rankers, each figure on tiny synthetic data,
and which figures main draws).

Usage:
    uv run pytest tests/scripts/test_report_figures.py
"""

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pytest  # noqa: E402
import report_figures  # noqa: E402
from matplotlib.text import Annotation  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402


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

    monkeypatch.setattr(report_figures, "save", record)
    return figures


def annotations(ax):
    """The texts of the annotations on ax, in drawing order."""
    return [t.get_text() for t in ax.texts if isinstance(t, Annotation)]


def ytick_labels(ax):
    """{rounded y: tick label} of ax."""
    return {
        round(y, 2): t.get_text()
        for y, t in zip(ax.get_yticks(), ax.get_yticklabels(), strict=True)
    }


# --- plot helpers ------------------------------------------------------------


def test_style_sets_the_surface_colour_and_an_x_grid():
    report_figures.style()

    assert plt.rcParams["axes.facecolor"] == report_figures.SURFACE
    assert plt.rcParams["axes.grid.axis"] == "x"
    assert plt.rcParams["axes.spines.top"] is False


def test_title_adds_a_left_aligned_suptitle():
    fig = plt.figure()

    report_figures.title(fig, "Heading")

    assert fig.get_suptitle() == "Heading"
    assert fig._suptitle.get_horizontalalignment() == "left"


def test_save_writes_png_and_svg_and_closes_the_figure(tmp_path):
    fig = plt.figure()

    report_figures.save(fig, tmp_path, "chart")

    assert (tmp_path / "chart.png").stat().st_size > 0
    assert (tmp_path / "chart.svg").stat().st_size > 0
    assert not plt.fignum_exists(fig.number)


def test_dot_draws_the_interval_then_the_labelled_estimate():
    _, ax = plt.subplots()

    report_figures.dot(ax, 2, 0.5, 0.3, 0.8, "red", text="+0.50", label="estimate")

    interval, point = ax.lines
    assert list(interval.get_xdata()) == [0.3, 0.8]
    assert list(interval.get_ydata()) == [2, 2]
    assert list(point.get_xdata()) == [0.5]
    assert point.get_label() == "estimate"
    assert annotations(ax) == ["+0.50"]


def test_dot_without_text_adds_no_annotation():
    _, ax = plt.subplots()

    report_figures.dot(ax, 0, 0.5, 0.3, 0.8, "red")

    assert annotations(ax) == []


def test_chance_line_marks_fifty_percent():
    _, ax = plt.subplots()

    report_figures.chance_line(ax)

    (line,) = ax.lines
    assert list(line.get_xdata()) == [0.5, 0.5]
    assert annotations(ax) == ["chance"]


def test_share_axis_runs_from_20_to_100_percent():
    _, ax = plt.subplots()

    report_figures.share_axis(ax)

    assert ax.get_xlim() == (0.2, 1.0)
    assert list(ax.get_xticks()) == pytest.approx([0.2, 0.4, 0.6, 0.8, 1.0])
    assert isinstance(ax.xaxis.get_major_formatter(), PercentFormatter)


# --- methods -----------------------------------------------------------------


def task_row(task_id, mean, passing, trials=3):
    """One task_results() row with 4 samples, `passing` of them passing."""
    return {
        "task_id": task_id,
        "trials": trials,
        "mean": mean,
        "passing_samples": passing,
        "samples": 4,
    }


def test_paired_uses_only_tasks_both_writers_have_trials_on(monkeypatch):
    results = {
        "base": [task_row("a", 1.0, 2), task_row("b", 2.0, 1), task_row("c", 9.0, 4, trials=0)],
        "other": [task_row("a", 1.5, 3), task_row("b", 2.5, 2), task_row("c", 0.0, 0)],
    }
    monkeypatch.setattr(report_figures, "task_results", lambda cfg: (results[cfg], None, None))

    r = report_figures.paired("base", "other", 50, 1)

    assert r["tasks"] == 2
    assert (r["base"], r["other"]) == (1.5, 2.0)
    # Every common task differs by the same amount, so the interval is a point.
    assert r["mean"] == pytest.approx((0.5, 0.5, 0.5))
    assert r["pass"] == pytest.approx((0.25, 0.25, 0.25))


def test_paired_interval_brackets_the_estimate(monkeypatch):
    results = {
        "base": [task_row("a", 1.0, 2), task_row("b", 1.0, 2)],
        "other": [task_row("a", 2.0, 2), task_row("b", 1.0, 2)],
    }
    monkeypatch.setattr(report_figures, "task_results", lambda cfg: (results[cfg], None, None))

    est, lo, hi = report_figures.paired("base", "other", 200, 3)["mean"]

    assert est == 0.5
    assert 0.0 <= lo <= est <= hi <= 1.0


def fake_paired(calls):
    """A paired() stand-in that records the configs it is given."""

    def paired(base_cfg, other_cfg, n, seed):
        calls.append(other_cfg)
        return {
            "tasks": 16,
            "base": 1.4,
            "other": 1.5,
            "mean": (0.1, -0.1, 0.3),
            "pass": (0.05, 0.0, 0.1),
        }

    return paired


def test_methods_figure_draws_a_row_per_writer_and_open_marks_for_seeds(
    monkeypatch, tmp_path, saved
):
    calls = []
    monkeypatch.setattr(report_figures, "load_config", lambda path: path)
    monkeypatch.setattr(report_figures, "paired", fake_paired(calls))
    monkeypatch.setattr(report_figures, "SEEDS", {"Trained": ["t_s2.yaml", "t_s3.yaml"]})

    report_figures.methods_figure([("Prompt", "p.yaml"), ("Trained", "t.yaml")], tmp_path, 10, 1)

    fig = saved["methods"]
    left, right = fig.axes
    assert calls == ["p.yaml", "t.yaml", "t_s2.yaml", "t_s3.yaml"]
    assert ytick_labels(left) == {1: "Prompt", 0: "Trained"}
    # 2 rows x (interval + estimate) + 2 seed marks + the zero line, per panel
    assert len(left.lines) == len(right.lines) == 7
    assert annotations(left) == ["1.50 vs 1.40"] * 2
    assert annotations(right) == ["+5"] * 2
    assert [t.get_text() for t in left.get_legend().get_texts()] == [
        "Estimate and 95% interval (trained writers: seed 42)",
        "Training seeds 2 and 3",
    ]
    assert "16 eval tasks" in fig.get_suptitle()


def test_methods_figure_has_no_legend_without_seed_runs(monkeypatch, tmp_path, saved):
    monkeypatch.setattr(report_figures, "load_config", lambda path: path)
    monkeypatch.setattr(report_figures, "paired", fake_paired([]))
    monkeypatch.setattr(report_figures, "SEEDS", {})

    report_figures.methods_figure([("Prompt", "p.yaml")], tmp_path, 10, 1)

    assert saved["methods"].axes[0].get_legend() is None


# --- variance ----------------------------------------------------------------


def test_components_turns_variance_components_into_shares(monkeypatch):
    scores = {"t1": {"p1": [[1.0]]}, "t2": {"p1": [[2.0]]}}
    seen = []

    def fake_components(sums):
        seen.append(sums)
        return {"program": 1.0, "program x sequence": 1.0, "trial": 2.0, "s": 3, "r": 2}

    monkeypatch.setattr(report_figures, "load_config", lambda path: path)
    monkeypatch.setattr(report_figures, "scored_programs", lambda cfg: (scores, [], {}))
    monkeypatch.setattr(report_figures, "variance_components", fake_components)

    shares, rel, tasks = report_figures.components("cfg.yaml")

    assert shares == [0.25, 0.25, 0.5]
    # 1 / (1 + 1/3 + 2/(3*2)): the program's share of its mean's variance
    assert rel == pytest.approx(0.6)
    assert tasks == 2
    assert len(seen[0]) == 2  # one set of sums per task


def test_components_gives_consistent_program_differences_all_the_variance(monkeypatch):
    # Two programs x two sequences x two reps; the programs differ, nothing else does.
    scores = {"t1": {"p1": [[0.0, 0.0], [0.0, 0.0]], "p2": [[3.0, 3.0], [3.0, 3.0]]}}
    monkeypatch.setattr(report_figures, "load_config", lambda path: path)
    monkeypatch.setattr(report_figures, "scored_programs", lambda cfg: (scores, [], {}))

    shares, rel, tasks = report_figures.components("cfg.yaml")

    assert shares == pytest.approx([1.0, 0.0, 0.0])
    assert rel == pytest.approx(1.0)
    assert tasks == 1


def fake_components_by_path():
    """components() results for the three collections the variance figure reads."""
    return {
        "configs/rtx5070_train.yaml": ([0.2, 0.3, 0.5], 0.4, 36),
        "configs/rtx5070_pc.yaml": ([0.1, 0.1, 0.8], 0.3, 2),
        "configs/rtx5070_eval.yaml": ([0.05, 0.15, 0.8], 0.18, 16),
    }


def test_variance_figure_stacks_three_shares_per_collection(monkeypatch, tmp_path, saved):
    monkeypatch.setattr(report_figures, "components", fake_components_by_path().__getitem__)

    reliabilities = report_figures.variance_figure(tmp_path)

    assert reliabilities == {"Train": 0.4, "Dev": 0.3, "Eval": 0.18}
    ax = saved["variance"].axes[0]
    assert len(ax.patches) == 9
    train = ax.patches[:3]  # the top row's bars, end to end
    assert [p.get_x() for p in train] == pytest.approx([0.0, 0.2, 0.5])
    assert [p.get_width() for p in train] == pytest.approx([0.2, 0.3, 0.5])
    assert ytick_labels(ax) == {2: "Train (36 tasks)", 1: "Dev (2 tasks)", 0: "Eval (16 tasks)"}


def test_variance_figure_writes_png_and_svg(monkeypatch, tmp_path):
    monkeypatch.setattr(report_figures, "components", fake_components_by_path().__getitem__)

    report_figures.variance_figure(tmp_path)

    assert sorted(p.name for p in tmp_path.iterdir()) == ["variance.png", "variance.svg"]


# --- implicit reward ---------------------------------------------------------


def test_rows_of_keeps_only_the_named_pair_set(tmp_path):
    path = tmp_path / "rewards.jsonl"
    rows = [{"set": "a.jsonl", "task_id": "t"}, {"set": "b.jsonl", "task_id": "u"}]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    assert report_figures.rows_of(path, "b.jsonl") == [rows[1]]


# base ranks rows 1 and 3 right, "shorter" only row 1, the dpo adapter all three.
PAIRS = [
    {"task_id": "t1", "base_chosen": -10.0, "base_rejected": -12.0, "chosen_tokens": 50,
     "rejected_tokens": 80, "dpo_chosen": -9.0, "dpo_rejected": -13.0},
    {"task_id": "t1", "base_chosen": -15.0, "base_rejected": -11.0, "chosen_tokens": 90,
     "rejected_tokens": 60, "dpo_chosen": -14.0, "dpo_rejected": -10.5},
    {"task_id": "t2", "base_chosen": -8.0, "base_rejected": -9.0, "chosen_tokens": 70,
     "rejected_tokens": 40, "dpo_chosen": -7.0, "dpo_rejected": -9.5},
]  # fmt: skip


def test_ranked_base_compares_the_base_models_log_probabilities():
    assert report_figures.ranked(PAIRS, "base", 50, 1)[0] == pytest.approx(2 / 3)


def test_ranked_shorter_prefers_the_program_with_fewer_tokens():
    assert report_figures.ranked(PAIRS, "shorter", 50, 1)[0] == pytest.approx(1 / 3)


def test_ranked_adapter_compares_implicit_rewards():
    assert report_figures.ranked(PAIRS, "dpo", 50, 1) == (1.0, 1.0, 1.0)


def test_ranked_adapter_subtracts_the_base_log_probability():
    # The adapter's raw log-probability favours the chosen program, but the
    # base model favours it far more, so the implicit reward favours the other.
    row = {"task_id": "t", "base_chosen": -5.0, "base_rejected": -11.0,
           "dpo_chosen": -10.0, "dpo_rejected": -11.0}  # fmt: skip

    assert report_figures.ranked([row], "dpo", 20, 1)[0] == 0.0


def test_label_noise_figure_draws_one_row_per_ranker_with_group_gaps(monkeypatch, tmp_path, saved):
    seen = []
    monkeypatch.setattr(report_figures, "rows_of", lambda path, set_name: [path.name])

    def fake_ranked(rows, name, n, seed):
        seen.append((rows[0], name))
        return 0.6, 0.5, 0.7

    monkeypatch.setattr(report_figures, "ranked", fake_ranked)

    report_figures.label_noise_figure(tmp_path, 10, 1)

    ax = saved["label_noise"].axes[0]
    # Groups of 1, 3, 5 and 2 rankers, a blank row between groups: 14 rows.
    assert list(ax.get_yticks()) == [13, 11, 10, 9, 7, 6, 5, 4, 3, 1, 0]
    assert ax.get_ylim() == pytest.approx((-0.6, 13.6))
    assert annotations(ax).count("60%") == 11
    assert [t.get_text() for t in ax.get_legend().get_texts()] == [
        "No noise",
        "Random swaps",
        "Noise per program",
        "No training",
    ]
    assert ("implicit_reward_noise.jsonl", "radon_f30") in seen
    assert ("implicit_reward_scorenoise.jsonl", "radon_rel18") in seen


def test_heldout_figure_draws_two_panels_and_the_noise_ceiling(monkeypatch, tmp_path, saved):
    got = {}

    def fake_ceiling(programs, reliability, draws, seed):
        got.update(reliability=reliability, draws=draws, seed=seed)
        return 0.55, 0.5, 0.6

    def fake_rows_of(path, set_name):
        return [set_name] * (3 if set_name.startswith("radon") else 5)

    monkeypatch.setattr(report_figures, "rows_of", fake_rows_of)
    monkeypatch.setattr(report_figures, "ranked", lambda rows, name, n, seed: (0.7, 0.6, 0.8))
    monkeypatch.setattr(report_figures, "load_programs", lambda *args: {})
    monkeypatch.setattr(report_figures, "ceiling", fake_ceiling)

    report_figures.heldout_figure(tmp_path, 10, 1, 0.1834)

    left, right = saved["heldout"].axes
    assert got == {"reliability": 0.18, "draws": 400, "seed": 1}
    assert left.get_title(loc="left") == "Radon pairs (3), labelled by MI"
    assert right.get_title(loc="left") == "Editing pairs (5), labelled by the editor"
    labels = ytick_labels(left)
    assert len(labels) == 6
    assert labels[0] == "Shorter program wins"
    # the ceiling's range is a band on the editing-pairs panel only
    assert len(left.patches) == 0
    (band,) = right.patches
    assert (band.get_x(), band.get_x() + band.get_width()) == pytest.approx((0.5, 0.6))
    assert any("55%" in text and "reliability 0.18" in text for text in annotations(right))


# --- main --------------------------------------------------------------------


def run_main(monkeypatch, *args):
    """Run main() with the figure functions replaced by recorders."""
    calls = []
    monkeypatch.setattr(
        report_figures,
        "methods_figure",
        lambda writers, out, n, seed: calls.append(("methods", writers, n)),
    )
    monkeypatch.setattr(
        report_figures, "variance_figure", lambda out: calls.append(("variance",)) or {"Eval": 0.2}
    )
    monkeypatch.setattr(
        report_figures, "label_noise_figure", lambda out, n, seed: calls.append(("label_noise",))
    )
    monkeypatch.setattr(
        report_figures,
        "heldout_figure",
        lambda out, n, seed, rel: calls.append(("heldout", rel)),
    )
    monkeypatch.setattr(sys, "argv", ["report_figures.py", *args])
    report_figures.main()
    return calls


def test_main_draws_every_figure_by_default(monkeypatch, tmp_path):
    calls = run_main(monkeypatch, "--out", str(tmp_path / "figures"))

    assert [c[0] for c in calls] == ["methods", "variance", "label_noise", "heldout"]
    assert (tmp_path / "figures").is_dir()


def test_main_heldout_alone_also_draws_variance_for_the_reliability(monkeypatch, tmp_path):
    calls = run_main(monkeypatch, "--only", "heldout", "--out", str(tmp_path))

    assert calls == [("variance",), ("heldout", 0.2)]


def test_main_appends_extra_writers_after_the_defaults(monkeypatch, tmp_path):
    calls = run_main(
        monkeypatch,
        *("--only", "methods", "--writer", "Extra=cfg.yaml", "--bootstrap", "7"),
        *("--out", str(tmp_path)),
    )

    ((name, writers, n),) = calls
    assert writers == [*report_figures.WRITERS.items(), ("Extra", "cfg.yaml")]
    assert n == 7
