"""Unit tests for scripts/eval_compare.py (pass rates, the task-by-task table,
the paired bootstrap summary and the command line), on synthetic task results.

Usage:
    uv run pytest tests/scripts/test_eval_compare.py
"""

import sys

import eval_compare
import pytest


def result(task_id, trials=4, samples=4, passing=2, mean=1.0, first=0.5, full=0.25):
    """One synthetic per-task row as eval_summary.task_results returns it."""
    return {
        "task_id": task_id,
        "trials": trials,
        "samples": samples,
        "passing_samples": passing,
        "mean": mean,
        "first": first,
        "full": full,
    }


BASE = [result("t1"), result("t2")]
OTHER = [
    result("t1", passing=3, mean=2.0, first=0.75, full=0.5),
    result("t2", passing=3, mean=2.0, first=0.75, full=0.5),
]


@pytest.fixture
def fake_results(monkeypatch):
    """Make task_results return the rows passed in place of a config."""
    monkeypatch.setattr(eval_compare, "task_results", lambda rows: (rows, None, None))


def test_rate_is_the_share_of_samples_passing_the_initial_checks():
    assert eval_compare.rate({"passing_samples": 3, "samples": 4}) == 0.75


def test_rate_is_zero_for_a_task_without_samples():
    assert eval_compare.rate({"passing_samples": 0, "samples": 0}) == 0.0


def test_compare_lists_only_tasks_with_trials_in_both_runs(fake_results):
    base = [result("t1"), result("t2"), result("only_base"), result("t3", trials=0)]
    other = [result("t1"), result("t2"), result("only_other"), result("t3")]
    text = eval_compare.compare(base, other, n=50, seed=1)
    task_lines = [line for line in text.splitlines() if line.startswith("| t")]
    assert [line.split(" | ")[0] for line in task_lines] == ["| t1", "| t2"]
    assert "only_base" not in text and "only_other" not in text


def test_compare_formats_one_task_row_base_to_other(fake_results):
    text = eval_compare.compare(BASE, OTHER, n=50, seed=1)
    assert "| t1 | 2/4 → 3/4 | 1.00 → 2.00 | 50% → 75% | 25% → 50% |" in text.splitlines()


def test_compare_rejects_runs_without_shared_edited_tasks(fake_results):
    base = [result("t1"), result("t2", trials=0)]
    with pytest.raises(ValueError, match="No shared tasks with recorded editing trials"):
        eval_compare.compare(base, [result("t2")], n=50, seed=1)


def test_compare_rejects_zero_bootstrap_resamples(fake_results):
    with pytest.raises(ValueError, match="resamples must be positive"):
        eval_compare.compare(BASE, OTHER, n=0, seed=1)


def test_compare_names_resamples_tasks_and_seed(fake_results):
    text = eval_compare.compare(BASE, OTHER, n=50, seed=7)
    assert "(other minus base; 50 resamples of the 2 tasks, seed 7):" in text


def test_compare_shows_the_score_difference_with_two_decimals(fake_results):
    # every task has the same difference, so the bootstrap interval is that value
    lines = eval_compare.compare(BASE, OTHER, n=50, seed=1).splitlines()
    assert "| Changes done before first failure | 1.00 | 2.00 | +1.00 | +1.00 to +1.00 |" in lines


def test_compare_shows_share_differences_in_points(fake_results):
    lines = eval_compare.compare(BASE, OTHER, n=50, seed=1).splitlines()
    assert "| First change works | 50% | 75% | +25 pts | +25 to +25 pts |" in lines
    assert "| Whole sequence works | 25% | 50% | +25 pts | +25 to +25 pts |" in lines
    assert (
        "| Writer samples passing the initial checks | 50% | 75% | +25 pts | +25 to +25 pts |"
        in lines
    )


def test_main_prints_the_tables_and_writes_them_to_out(monkeypatch, capsys, tmp_path, fake_results):
    configs = {"base.yaml": BASE, "other.yaml": OTHER}
    monkeypatch.setattr(eval_compare, "load_config", lambda path: configs[path.name])
    out = tmp_path / "compare.md"
    argv = ["eval_compare.py", "--base", "base.yaml", "--other", "other.yaml"]
    monkeypatch.setattr(sys, "argv", [*argv, "--bootstrap", "30", "--out", str(out)])
    eval_compare.main()
    printed = capsys.readouterr().out
    assert printed == eval_compare.compare(BASE, OTHER, 30, 20261105) + "\n"
    assert out.read_text(encoding="utf-8") == printed


def test_main_passes_bootstrap_and_seed_and_writes_no_file_without_out(
    monkeypatch, capsys, tmp_path
):
    calls = []
    monkeypatch.setattr(eval_compare, "load_config", lambda path: path.name)
    monkeypatch.setattr(eval_compare, "compare", lambda *a: calls.append(a) or "TABLE")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["x", "--base", "a.yaml", "--other", "b.yaml", "--seed", "3"])
    eval_compare.main()
    assert calls == [("a.yaml", "b.yaml", 20000, 3)]
    assert capsys.readouterr().out == "TABLE\n"
    assert list(tmp_path.iterdir()) == []


def test_main_requires_both_configs(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["x", "--base", "a.yaml"])
    with pytest.raises(SystemExit):
        eval_compare.main()


def test_main_rejects_incompatible_runs_without_writing_a_report(
    monkeypatch, capsys, tmp_path, fake_results
):
    configs = {"a.yaml": [result("t1")], "b.yaml": [result("t2")]}
    monkeypatch.setattr(eval_compare, "load_config", lambda path: configs[path.name])
    out = tmp_path / "comparison.md"
    argv = ["x", "--base", "a.yaml", "--other", "b.yaml", "--out", str(out)]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as raised:
        eval_compare.main()
    assert raised.value.code == 2
    assert "No shared tasks with recorded editing trials" in capsys.readouterr().err
    assert not out.exists()
