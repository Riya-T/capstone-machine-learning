"""Unit tests for scripts/commit_counterfactual.py (the commit-point rewrite,
the design classifier, the save-placement labels and the report tables).

All inputs are small synthetic programs, tmp_path files and fakes; nothing
touches the real store, sandbox or models.

Usage:
    uv run pytest tests/scripts/test_commit_counterfactual.py
"""

import ast
import json
import sqlite3
import sys
from argparse import Namespace
from types import SimpleNamespace

import commit_counterfactual as cc
import diagnostics
import pytest

# A copy version as copy_counterfactual.py makes it: all state in self._state,
# every public changing method works on a deep copy and stores it.
COPY = '''\
import copy


class Shelf:
    def __init__(self):
        self._state = {}
        self._state["items"] = {}

    def add(self, name, count):
        """Put count items on the shelf."""
        new = copy.deepcopy(self._state)
        if count <= 0:
            raise ValueError("count must be positive")
        new["items"][name] = new["items"].get(name, 0) + count
        self._state = new

    def take(self, name):
        new = copy.deepcopy(self._state)
        if name not in new["items"]:
            raise KeyError(name)
        count = new["items"].pop(name)
        self._state = new
        return count

    def count(self, name):
        return self._state["items"].get(name, 0)
'''

# The same program before the copy-on-write rewrite: plain attributes.
PLAIN = """\
class Shelf:
    def __init__(self):
        self.items = {}

    def add(self, name, count):
        self.items[name] = self.items.get(name, 0) + count
"""


def shelf(code):
    """Execute program text and return a new instance of its Shelf class."""
    namespace = {}
    exec(compile(code, "<shelf>", "exec"), namespace)
    return namespace["Shelf"]()


def expr(src):
    """The AST node of one Python expression."""
    return ast.parse(src, mode="eval").body


def stmt(src):
    """The AST node of one Python statement."""
    return ast.parse(src).body[0]


# --- is_docstring ----------------------------------------------------------


@pytest.mark.parametrize(
    ("src", "expected"), [('"""Doc."""', True), ("x = 1", False), ("f()", False)]
)
def test_is_docstring_only_accepts_a_bare_constant(src, expected):
    assert cc.is_docstring(stmt(src)) is expected


# --- commit_variant --------------------------------------------------------


def test_commit_variant_routes_every_store_through_the_commit_method():
    text = cc.commit_variant(COPY)

    assert "    def _commit(self, new):\n        self._state = new" in text
    assert text.count("self._commit(new)") == 2  # add and take
    assert text.count("self._state = new") == 1  # only inside _commit


def test_commit_variant_inserts_the_method_right_after_init():
    lines = cc.commit_variant(COPY).split("\n")
    order = [line.strip() for line in lines if line.strip().startswith("def ")]

    assert order[:3] == [
        "def __init__(self):",
        "def _commit(self, new):",
        "def add(self, name, count):",
    ]


def test_commit_variant_keeps_the_behaviour_of_the_copy_version():
    before, after = shelf(COPY), shelf(cc.commit_variant(COPY))
    for box in (before, after):
        box.add("pen", 2)
        box.add("pen", 1)
        with pytest.raises(ValueError):
            box.add("cup", 0)
        assert box.take("pen") == 3

    assert after._state == before._state == {"items": {}}


def test_commit_variant_names_the_method_as_asked():
    text = cc.commit_variant(COPY, cc.SETTER)

    assert "def _set_state(self, new):" in text
    assert "self._set_state(new)" in text
    assert "_commit" not in text


@pytest.mark.parametrize(
    ("code", "reason"),
    [
        (COPY + "# _commit\n", "name _commit taken"),
        (PLAIN, "not a copy version"),
        (
            COPY + "\n    def reset(self):\n        self._state = {}\n",
            "state stored outside the copy pattern",
        ),
        (
            COPY.replace(
                '        count = new["items"].pop(name)\n        self._state = new',
                '        count = new["items"].pop(name); self._state = new',
            ),
            "a statement shares its line",
        ),
        (
            "class Shelf:\n    def __init__(self):\n        self._state = {}\n\n"
            "    def size(self):\n        return len(self._state)\n",
            "no state stored by a public method",
        ),
    ],
    ids=["name taken", "plain", "store outside pattern", "shared line", "no store"],
)
def test_commit_variant_refuses_programs_it_cannot_rewrite(code, reason):
    with pytest.raises(cc.Unsafe, match=reason):
        cc.commit_variant(code)


# --- small AST helpers -----------------------------------------------------


@pytest.mark.parametrize(
    ("src", "expected"),
    [
        ("self.history.append(x)", True),
        ("self.stack.push(x)", True),
        ("self.redo_stack.append(x)", False),
        ("history.append(x)", False),
        ("self.history.pop()", False),
        ("self.a.b.append(x)", False),
    ],
)
def test_is_save_detects_pushes_onto_an_undo_stack(src, expected):
    assert cc.is_save(expr(src)) is expected


@pytest.mark.parametrize(
    ("src", "expected"),
    [
        ("self._state = new", True),
        ("self.other = new", False),
        ("self._state['a'] = 1", False),
        ("self._state += x", False),
        ("x = self._state", False),
    ],
)
def test_is_store_detects_assignments_of_the_whole_state(src, expected):
    assert cc.is_store(stmt(src)) is expected


@pytest.mark.parametrize(
    ("src", "names", "expected"),
    [
        ("self.save(x)", {"save"}, "save"),
        ("self.save(x)", {"other"}, None),
        ("obj.save(x)", {"save"}, None),
        ("save(x)", {"save"}, None),
    ],
)
def test_self_call_names_calls_of_the_listed_methods(src, names, expected):
    assert cc.self_call(expr(src), names) == expected


@pytest.mark.parametrize(
    ("src", "expected"), [("self.a", "a"), ("other.a", None), ("self.a.b", None), ("self", None)]
)
def test_self_attr_names_only_direct_self_attributes(src, expected):
    assert cc.self_attr(expr(src)) == expected


def test_copied_state_maps_locals_to_the_attributes_they_copy():
    fn = stmt(
        "def f(self):\n"
        "    a = copy.deepcopy(self.items)\n"
        "    b = deepcopy(self.log)\n"
        "    c = copy.copy(self.meta)\n"
        "    d = list(self.items)\n"
        "    e = copy.deepcopy(other)\n"
        "    g = copy.deepcopy(self.x.y)\n"
    )

    assert cc.copied_state(fn) == {"a": "items", "b": "log", "c": "meta"}


# --- commit_design ---------------------------------------------------------

# A commit point on an attribute other than _state: the public method copies,
# the private method stores.
COMMIT_ITEMS = """\
import copy


class Shelf:
    def __init__(self):
        self._items = []

    def _save(self, items):
        self._items = items

    def add(self, name):
        items = copy.deepcopy(self._items)
        items.append(name)
        self._save(items)
"""


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (COPY, "copy-on-write"),
        (cc.commit_variant(COPY), "commit point"),
        (COMMIT_ITEMS, "commit point"),
        (PLAIN, "other"),
        ("class Shelf(:\n", "other"),
        (
            "import copy\nclass Shelf:\n    def items(self):\n"
            "        return copy.deepcopy(self._items)\n",
            "other",
        ),
        (
            "import copy\nclass Shelf:\n    def add(self):\n"
            "        x = copy.deepcopy(self.a)\n        self.b = x\n",
            "other",
        ),
    ],
    ids=["copy", "commit", "commit on _items", "plain", "syntax error", "getter", "other attr"],
)
def test_commit_design_classifies_the_three_designs(code, expected):
    assert cc.commit_design(code) == expected


def test_commit_design_calls_a_class_with_any_direct_store_copy_on_write():
    mixed = COMMIT_ITEMS + (
        "\n    def drop(self, name):\n"
        "        items = copy.deepcopy(self._items)\n"
        "        items.remove(name)\n"
        "        self._items = items\n"
    )

    assert cc.commit_design(mixed) == "copy-on-write"


# --- where_saved -----------------------------------------------------------

HEADER = """\
import copy


class Shelf:
    def __init__(self):
        self._state = {}
        self._history = []
"""
CHECK = """
    def add(self, name):
        new = copy.deepcopy(self._state)
        if name in new:
            raise KeyError(name)
        new[name] = 1
"""


@pytest.mark.parametrize(
    ("methods", "expected"),
    [
        (
            CHECK.replace(
                "        new = copy",
                "        self._history.append(copy.deepcopy(self._state))\n        new = copy",
            )
            + "        self._state = new\n",
            "before a check that raises",
        ),
        (
            CHECK + "        self._history.append(self._state)\n        self._state = new\n",
            "after the checks, before the store",
        ),
        (
            CHECK + "        self._state = new\n        self._history.append(self._state)\n",
            "after the store (saves the new state)",
        ),
        (CHECK + "        self._state = new\n", "no save"),
    ],
    ids=["before check", "between", "after store", "no save"],
)
def test_where_saved_places_a_direct_save(methods, expected):
    assert cc.where_saved(HEADER + methods) == [expected]


@pytest.mark.parametrize(
    ("helper", "expected"),
    [
        (
            "    def _commit(self, new):\n"
            "        self._history.append(self._state)\n"
            "        self._state = new\n",
            "after the checks, before the store",
        ),
        (
            "    def _commit(self, new):\n"
            "        self._state = new\n"
            "        self._history.append(self._state)\n",
            "after the store (saves the new state)",
        ),
    ],
    ids=["saves the old state", "saves the new state"],
)
def test_where_saved_judges_a_commit_helper_by_its_own_order(helper, expected):
    code = HEADER + "\n" + helper + CHECK + "        self._commit(new)\n"

    assert cc.where_saved(code) == [expected]


def test_where_saved_counts_a_save_helper_at_its_call():
    save = "\n    def _save(self):\n        self._history.append(copy.deepcopy(self._state))\n"
    body = CHECK.replace("        new = copy", "        self._save()\n        new = copy")
    code = HEADER + save + body + "        self._state = new\n"

    assert cc.where_saved(code) == ["before a check that raises"]


def test_where_saved_skips_methods_that_neither_save_nor_store():
    getter = "\n    def items(self):\n        return copy.deepcopy(self._state)\n"
    plain = "\n    def size(self):\n        return len(self._state)\n"

    assert cc.where_saved(HEADER + getter + plain) == []


def test_where_saved_marks_unparsable_answers():
    assert cc.where_saved("class Shelf(:\n") == ["unparsable"]


# --- answers and save_table ------------------------------------------------


def make_store(folder, texts):
    """Write a tiny harness.sqlite with one model_calls row per text."""
    db = sqlite3.connect(folder / "harness.sqlite")
    db.execute("create table model_calls (response_text text)")
    db.executemany("insert into model_calls values (?)", [(t,) for t in texts])
    db.commit()
    db.close()


def test_answers_keeps_the_longest_block_of_matching_answers(tmp_path, monkeypatch):
    code = "class A:\n    def undo(self):\n        self._commit(new)\n"
    make_store(
        tmp_path,
        [
            f"Short:\n```python\nx = 1\n```\nFull:\n```python file=a.py\n{code}```\n",
            "self._commit( without an undo method",
            "self._commit( and def undo, but no code block",
            "```python\nself._commit(new)  # def undo, excluded\n```\n",
            "```python\ndef undo(self): pass\n```\n",  # no marker
        ],
    )
    monkeypatch.setattr(cc, "STORE", str(tmp_path))

    assert cc.answers("self._commit(", exclude=("excluded",)) == [code]


def test_save_table_prints_one_row_per_version_with_answers(monkeypatch, capsys):
    before = HEADER + CHECK.replace(
        "        new = copy", "        self._history.append(1)\n        new = copy"
    )
    before += "        self._state = new\n"
    between = HEADER + CHECK + "        self._history.append(1)\n        self._state = new\n"
    no_save = HEADER + CHECK + "        self._state = new\n"
    codes = {"new = copy.deepcopy(self._state)": [before, no_save], "self._commit(": [between]}
    asked = {}

    def fake_answers(marker, exclude=()):
        """Return the synthetic answers for a marker and note the exclusions."""
        asked[marker] = exclude
        return codes.get(marker, [])

    monkeypatch.setattr(cc, "answers", fake_answers)
    cc.save_table()
    out = capsys.readouterr().out

    assert "| copy | 2 | 1 (50%) | 0 (0%) | 0 (0%) | 1 (50%) |" in out
    assert "| commit | 1 | 0 (0%) | 1 (100%) | 0 (0%) | 0 (0%) |" in out
    assert "| setter |" not in out
    assert asked["new = copy.deepcopy(self._state)"] == ("_commit(", "_set_state(")


# --- subcommands -----------------------------------------------------------


def test_run_labels_the_commit_or_setter_versions(monkeypatch):
    calls = []
    monkeypatch.setattr(cc, "label", lambda *a: calls.append(a))

    cc.run(Namespace(setter=False, hours=2.0, store="s"))
    cc.run(Namespace(setter=True, hours=1.0, store="s"))

    assert calls == [
        ("commit", cc.MANIFEST, cc.TRIALS, 2.0, "s"),
        ("setter", cc.SETTER_MANIFEST, cc.SETTER_TRIALS, 1.0, "s"),
    ]


def test_pairs_pairs_the_commit_version_with_the_original(monkeypatch):
    calls = {}

    def fake_load(*args):
        """Record the arguments and return stand-ins for (labelled, scores, steps)."""
        calls["load"] = args
        return "L", "S", None

    monkeypatch.setattr(cc, "load", fake_load)
    monkeypatch.setattr(cc, "write_pairs", lambda *a: calls.setdefault("write", a))

    cc.pairs(Namespace(name="hist2_commit"))

    assert calls["load"] == (cc.ARMS, cc.MANIFEST, (cc.COPY_TRIALS, cc.TRIALS))
    assert calls["write"] == (
        "hist2_commit",
        "commit",
        ("copy_on_write", "commit_point"),
        "L",
        "S",
    )


def fake_sandbox(monkeypatch, module, failing_file):
    """Replace the config, tasks, runner and evaluator that prepare uses with
    fakes; the evaluator fails only programs whose file is failing_file."""
    import harness.registry
    import harness.sandbox.evaluator
    import harness.sandbox.runner

    class Evaluator:
        """Initial checks that pass every program but the failing file."""

        def __init__(self, runner, workers=1):
            """Accept the runner and worker count like the real evaluator."""

        def check_initial(self, program, task):
            """Pass unless the program's file is the failing one."""
            return SimpleNamespace(passed=failing_file not in program)

    cfg = SimpleNamespace(tasks=None, execution=SimpleNamespace(sandbox_workers=1))
    monkeypatch.setattr(module, "load_config", lambda path: cfg)
    monkeypatch.setattr(harness.registry, "load_tasks", lambda tasks: {"t": object()})
    runner = SimpleNamespace(ensure_image=lambda: None)
    monkeypatch.setattr(harness.sandbox.runner, "make_runner", lambda cfg, owner: runner)
    monkeypatch.setattr(harness.sandbox.evaluator, "Evaluator", Evaluator)


@pytest.mark.parametrize(
    ("setter", "arm", "method"), [(False, "commit", "_commit"), (True, "setter", "_set_state")]
)
def test_prepare_writes_the_versions_that_pass_and_counts_the_rest(
    tmp_path, monkeypatch, capsys, setter, arm, method
):
    programs = [
        {"task": "t", "candidate": "a" * 16, "file": "good.py"},
        {"task": "t", "candidate": "b" * 16, "file": "plain.py"},
        {"task": "t", "candidate": "c" * 16, "file": "bad.py"},
    ]
    for m, code in zip(programs, (COPY, PLAIN, COPY), strict=True):
        f = tmp_path / "t" / m["candidate"][:12] / "copy" / m["file"]
        f.parent.mkdir(parents=True)
        f.write_text(code)
    source = tmp_path / "source.json"
    source.write_text(json.dumps({"seed": 1, "programs": programs}))
    out = tmp_path / "out.json"
    monkeypatch.setattr(cc, "OUT", tmp_path)
    monkeypatch.setattr(cc, "MANIFEST" if setter else "COPY_MANIFEST", source)
    monkeypatch.setattr(cc, "SETTER_MANIFEST" if setter else "MANIFEST", out)
    fake_sandbox(monkeypatch, cc, "bad.py")

    cc.prepare(Namespace(setter=setter))

    made = (tmp_path / "t" / ("a" * 12) / arm / "good.py").read_text()
    assert f"def {method}(self, new):" in made
    data = json.loads(out.read_text())
    assert data["seed"] == 1 and data["programs"] == programs[:1]
    assert data["arms"] == list(cc.SETTER_ARMS if setter else cc.ARMS)
    printed = capsys.readouterr().out
    assert f"{arm} versions: 1 of 3" in printed
    assert "'not a copy version': 1" in printed
    assert f"'{arm} version fails the initial checks': 1" in printed


def write_versions(folder, versions):
    """Write one manifest program's versions (arm -> code) under folder and
    return its manifest entry."""
    m = {"task": "t", "candidate": "abcdef0123456789", "file": "shelf.py"}
    for arm, code in versions.items():
        f = folder / "t" / "abcdef012345" / arm / "shelf.py"
        f.parent.mkdir(parents=True)
        f.write_text(code)
    return m


def test_designs_check_classifies_each_rewritten_version(tmp_path, monkeypatch, capsys):
    versions = {
        "original": PLAIN,
        "rewritten": PLAIN,
        "copy": COPY,
        "commit": cc.commit_variant(COPY),
    }
    m = write_versions(tmp_path, versions)
    manifest = tmp_path / "commit_manifest.json"
    manifest.write_text(json.dumps({"programs": [m]}))
    monkeypatch.setattr(cc, "OUT", tmp_path)
    monkeypatch.setattr(cc, "MANIFEST", manifest)

    cc.designs(Namespace(check=True, writer=[]))

    assert capsys.readouterr().out.splitlines() == [
        "original: {'other': 1}",
        "rewritten: {'other': 1}",
        "copy: {'copy-on-write': 1}",
        "commit: {'commit point': 1}",
    ]


def test_designs_prints_a_row_per_writer(monkeypatch, capsys):
    commit = cc.commit_variant(COPY)
    candidates = [
        ("c1", True, commit),
        ("c2", True, COPY),
        ("c3", True, PLAIN),
        ("c4", False, commit),
    ]
    records = [
        SimpleNamespace(
            task_id="t",
            candidates=[
                SimpleNamespace(candidate_id=c, initially_passed=p) for c, p, _ in candidates
            ],
        )
    ]
    programs = {c: {"shelf.py": code.encode()} for c, _, code in candidates}
    scores = {"t": {"c1": [[2, 2], [1, 1]], "c3": [[0], [1]]}}  # c2 was not edited
    monkeypatch.setattr(cc, "load_config", lambda path: path)
    monkeypatch.setattr(diagnostics, "scored_programs", lambda cfg: (scores, records, programs))

    cc.designs(Namespace(check=False, writer=["base=base.yaml"]))
    lines = capsys.readouterr().out.splitlines()

    assert lines[0] == (
        "| Writer | Passing programs | commit point | copy-on-write | other "
        "| Mean score per design | All samples with a commit point |"
    )
    assert lines[2] == (
        "| base | 3 | 1 (33%) | 1 (33%) | 1 (33%) "
        "| commit point 1.50 (1), other 0.50 (1) | 2 of 4 |"
    )


def labelled_runs(arms, undo_ok, score):
    """Synthetic load() output: two programs on two tasks, every arm on
    sequences s1 (an undo step, working only for arms in undo_ok) and s2;
    score(arm) gives the arm's score on both sequences."""
    labelled = [{"task": "t1", "candidate": "c1"}, {"task": "t2", "candidate": "c2"}]
    scores, steps = {}, {}
    for m in labelled:
        for arm in arms:
            scores[(m["candidate"], arm)] = {"s1": score(arm), "s2": score(arm)}
            status = "success" if arm in undo_ok else "failure"
            steps[(m["candidate"], arm, "s1")] = [{"kind": "undo", "status": status}]
            steps[(m["candidate"], arm, "s2")] = [{"kind": "add", "status": "success"}]
    return labelled, scores, steps


def test_report_prints_the_versions_table_and_planned_comparisons(tmp_path, monkeypatch, capsys):
    level = {"original": 1, "rewritten": 1, "copy": 2, "commit": 3}
    monkeypatch.setattr(cc, "load", lambda *a: labelled_runs(cc.ARMS, {"commit"}, level.get))
    monkeypatch.setattr(cc, "SETTER_TRIALS", tmp_path / "missing.jsonl")
    monkeypatch.setattr(cc, "save_table", lambda: print("SAVE TABLE"))

    cc.report(None)
    out = capsys.readouterr().out

    assert "Programs with all four versions edited on every sequence: 2" in out
    assert "| original | 1.00 | 0 of 2 |" in out
    assert "| commit | 3.00 | 2 of 2 |" in out
    assert "L3. Commit - copy: +1.00 (95% over 2 tasks +1.00 to +1.00)" in out
    assert "L4. Commit - original: +2.00" in out
    assert "Name control" not in out
    assert out.rstrip().endswith("SAVE TABLE")


def test_setter_report_compares_the_setter_with_commit_and_copy(monkeypatch, capsys):
    level = {"original": 1, "rewritten": 1, "copy": 2, "commit": 3, "setter": 3}
    monkeypatch.setattr(cc, "load", lambda *a: labelled_runs(cc.SETTER_ARMS, set(), level.get))

    cc.setter_report()
    out = capsys.readouterr().out

    assert "all five versions edited on every sequence: 2" in out
    assert "| setter | 3.00 | 0 of 2 |" in out
    assert "| original |" not in out
    assert "N1. Setter - commit: +0.00" in out
    assert "N2. Setter - copy: +1.00" in out


# --- main ------------------------------------------------------------------


def call_main(monkeypatch, argv):
    """Run main() with argv, every subcommand replaced by a recorder; return
    (subcommand name, parsed arguments)."""
    called = []
    for name in ("prepare", "run", "report", "pairs", "designs"):
        monkeypatch.setattr(cc, name, lambda args, name=name: called.append((name, args)))
    monkeypatch.setattr(sys, "argv", ["commit_counterfactual.py", *argv])
    cc.main()
    return called[0]


@pytest.mark.parametrize(
    ("argv", "name", "expected"),
    [
        (["prepare"], "prepare", {"setter": False}),
        (["prepare", "--setter"], "prepare", {"setter": True}),
        (["run"], "run", {"hours": 8.0, "store": cc.STORE, "setter": False}),
        (
            ["run", "--hours", "2.5", "--store", "/tmp/s", "--setter"],
            "run",
            {"hours": 2.5, "store": "/tmp/s", "setter": True},
        ),
        (["report"], "report", {}),
        (["pairs"], "pairs", {"name": "hist2_commit"}),
        (["designs", "--check"], "designs", {"check": True, "writer": []}),
        (
            ["designs", "--writer", "a=x.yaml", "--writer", "b=y.yaml"],
            "designs",
            {"check": False, "writer": ["a=x.yaml", "b=y.yaml"]},
        ),
    ],
)
def test_main_parses_each_subcommand(monkeypatch, argv, name, expected):
    called, args = call_main(monkeypatch, argv)

    assert called == name
    assert {k: getattr(args, k) for k in expected} == expected


def test_main_requires_a_subcommand(monkeypatch):
    with pytest.raises(SystemExit):
        call_main(monkeypatch, [])
