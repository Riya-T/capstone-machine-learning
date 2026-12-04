"""Unit tests for design-probe program loading and trial progression.

Usage: Run with ``uv run pytest tests/scripts/test_design_probe.py``.
"""

from types import SimpleNamespace

from scripts.design_probe import failed_tests, read_program, run_trial


def test_read_program_keeps_relative_paths_and_skips_bytecode_caches(tmp_path):
    (tmp_path / "package").mkdir()
    (tmp_path / "package" / "module.py").write_bytes(b"value = 1")
    (tmp_path / "package" / "__pycache__").mkdir()
    (tmp_path / "package" / "__pycache__" / "module.pyc").write_bytes(b"ignored")

    assert read_program(tmp_path) == {"package/module.py": b"value = 1"}


def test_failed_tests_reports_only_nonpassing_case_names():
    result = SimpleNamespace(
        cases=[
            SimpleNamespace(node_id="test_file.py::test_passes", outcome="passed"),
            SimpleNamespace(node_id="test_file.py::TestGroup::test_fails", outcome="failed"),
        ]
    )

    assert failed_tests(result) == ["test_fails"]


def test_run_trial_stops_after_first_failed_evaluation():
    steps = [
        SimpleNamespace(change=SimpleNamespace(id="first")),
        SimpleNamespace(change=SimpleNamespace(id="second")),
        SimpleNamespace(change=SimpleNamespace(id="third")),
    ]
    outcomes = [
        SimpleNamespace(status="done", turns=1, reason=None, program={"file.py": b"1"}),
        SimpleNamespace(status="done", turns=2, reason=None, program={"file.py": b"2"}),
    ]

    class Editor:
        def __init__(self):
            self.edited = []

        def view(self, program):
            return program

        def edit(self, backend, current, step):
            self.edited.append(step.change.id)
            return outcomes.pop(0)

    class Evaluator:
        def __init__(self):
            self.checked = []

        def check_step(self, program, step):
            self.checked.append(step.change.id)
            status = "success" if step.change.id == "first" else "failure"
            feature = SimpleNamespace(passed=1, total=1, cases=[])
            return SimpleNamespace(
                status=status,
                new_feature=feature,
                existing=feature,
            )

    editor = Editor()
    evaluator = Evaluator()

    result = run_trial(editor, evaluator, object(), {"file.py": b"0"}, SimpleNamespace(steps=steps))

    assert [row["status"] for row in result] == ["success", "failure"]
    assert editor.edited == ["first", "second"]
    assert evaluator.checked == ["first", "second"]
