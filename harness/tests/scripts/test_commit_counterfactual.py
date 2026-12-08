"""Unit tests for the commit-point rewrite and the design classifiers.

Covers commit_variant (the rewritten text, that it keeps the program's
behaviour, the setter name and each reason it refuses a program), the AST
predicates (is_docstring, is_save, is_store, self_call, self_attr),
where_saved, copied_state, commit_design, and answers on a temporary model
call cache. The subcommands that need the sandbox or a model (prepare, run,
pairs, designs) are not tested here.

Usage: Run with ``uv run pytest tests/scripts/test_commit_counterfactual.py``.
"""

import ast
import sqlite3

import commit_counterfactual
import pytest
from commit_counterfactual import (
    SETTER,
    Unsafe,
    answers,
    commit_design,
    commit_variant,
    copied_state,
    is_docstring,
    is_save,
    is_store,
    self_attr,
    self_call,
    where_saved,
)
from copy_counterfactual import cow_variant

# A copy version, as copy_counterfactual.cow_variant writes it.
COPY = cow_variant('''class Bank:
    def __init__(self):
        self._balances = {}

    def deposit(self, name, amount):
        """Add a positive amount."""
        if amount <= 0:
            raise ValueError("amount")
        self._balances[name] = self._balances.get(name, 0) + amount
        return self._balances[name]

    def reset(self):
        self._balances.clear()

    def balance(self, name):
        return self._balances.get(name, 0)
''')

PLAIN = """class Bank:
    def __init__(self):
        self._balances = {}

    def deposit(self, name, amount):
        self._balances[name] = amount
"""


def node(text):
    """The expression or statement node of one line of code."""
    stmt = ast.parse(text).body[0]
    return stmt.value if isinstance(stmt, ast.Expr) else stmt


def make(code):
    """Execute code and return a new Bank from it."""
    namespace = {}
    exec(code, namespace)
    return namespace["Bank"]()


def test_commit_variant_routes_every_store_through_one_method():
    text = commit_variant(COPY)

    commit_method = "    def _commit(self, new):\n        self._state = new\n"
    assert "self._state = new" not in text.replace(commit_method, "")
    assert text.count("self._commit(new)") == 2  # before the return, and at the end of reset
    # the method goes right after __init__, at the class's indentation
    assert (
        "    def __init__(self):\n"
        "        self._state = {}\n"
        '        self._state["balances"] = {}\n'
        "\n"
        "    def _commit(self, new):\n"
        "        self._state = new\n"
    ) in text


def test_commit_variant_keeps_behaviour():
    copy, commit = make(COPY), make(commit_variant(COPY))

    for bank in (copy, commit):
        assert bank.deposit("a", 3) == 3
        with pytest.raises(ValueError):
            bank.deposit("a", -1)
    assert commit.balance("a") == copy.balance("a") == 3
    commit.reset()
    assert commit.balance("a") == 0


def test_commit_variant_names_the_method_as_asked():
    text = commit_variant(COPY, SETTER)

    assert f"def {SETTER}(self, new):" in text
    assert f"self.{SETTER}(new)" in text
    assert "_commit" not in text


@pytest.mark.parametrize(
    ("code", "reason"),
    [
        (COPY.replace("def reset", "def _commit_all"), "name _commit taken"),
        (PLAIN, "not a copy version"),
        ("class Bank:\n    _state = {}\n", "not a copy version"),
        (
            COPY.replace(
                "        self._state = new\n        return",
                "        self._state = {}\n        return",
            ),
            "outside the copy pattern",
        ),
        (
            COPY.replace(
                "        self._state = new\n        return",
                "        x = 1; self._state = new\n        return",
            ),
            "shares its line",
        ),
    ],
)
def test_commit_variant_refuses_programs_it_does_not_apply_to(code, reason):
    with pytest.raises(Unsafe, match=reason):
        commit_variant(code)


def test_commit_variant_refuses_a_copy_version_that_never_stores():
    code = """import copy


class Bank:
    def __init__(self):
        self._state = {}

    def peek(self):
        return self._state
"""

    with pytest.raises(Unsafe, match="no state stored"):
        commit_variant(code)


def test_is_docstring_matches_only_bare_constants():
    assert is_docstring(ast.parse('"""Doc."""').body[0])
    assert not is_docstring(ast.parse("x = 1").body[0])


def test_is_save_matches_appends_to_self_attributes_except_redo_stacks():
    assert is_save(node("self._history.append(x)"))
    assert is_save(node("self._undo.push(x)"))
    assert not is_save(node("self._redo_stack.append(x)"))
    assert not is_save(node("history.append(x)"))
    assert not is_save(node("self._history.pop()"))


def test_is_store_matches_only_assignments_to_self_state():
    assert is_store(node("self._state = new"))
    assert not is_store(node("self._other = new"))
    assert not is_store(node("new = self._state"))


def test_self_call_and_self_attr_name_the_member():
    assert self_call(node("self._commit(new)"), {"_commit"}) == "_commit"
    assert self_call(node("self.other(new)"), {"_commit"}) is None
    assert self_call(node("other._commit(new)"), {"_commit"}) is None
    assert self_attr(node("self._state")) == "_state"
    assert self_attr(node("other._state")) is None


def answer(method_body, extra=""):
    """An editor answer: a copy-version class with undo history, one public
    method with the given body, and optional extra methods."""
    return f"""import copy


class Bank:
    def __init__(self):
        self._state = {{}}
        self._history = []

    def add(self, key):
{method_body}
{extra}"""


SAVE = "        self._history.append(copy.deepcopy(self._state))\n"
COPY_LINE = "        new = copy.deepcopy(self._state)\n"
CHECK = "        if key in new:\n            raise ValueError(key)\n"
CHANGE = "        new[key] = 1\n"
STORE = "        self._state = new\n"
COMMIT = "        self._commit(new)\n"


@pytest.mark.parametrize(
    ("body", "extra", "expected"),
    [
        (COPY_LINE + SAVE + CHECK + CHANGE + STORE, "", "before a check that raises"),
        (COPY_LINE + CHECK + SAVE + CHANGE + STORE, "", "after the checks, before the store"),
        (COPY_LINE + CHECK + CHANGE + STORE + SAVE, "", "after the store (saves the new state)"),
        (COPY_LINE + CHECK + CHANGE + STORE, "", "no save"),
        (
            COPY_LINE + CHECK + CHANGE + COMMIT,
            "\n    def _commit(self, new):\n"
            "        self._history.append(self._state)\n"
            "        self._state = new\n",
            "after the checks, before the store",
        ),
        (
            COPY_LINE + CHECK + CHANGE + COMMIT,
            "\n    def _commit(self, new):\n"
            "        self._state = new\n"
            "        self._history.append(self._state)\n",
            "after the store (saves the new state)",
        ),
        (
            COPY_LINE + SAVE.replace("_history", "_redo") + CHECK + CHANGE + STORE,
            "",
            "no save",
        ),
    ],
)
def test_where_saved_places_the_undo_save_relative_to_checks_and_store(body, extra, expected):
    assert where_saved(answer(body, extra)) == [expected]


def test_where_saved_skips_methods_without_a_copy_and_reports_unparsable_code():
    assert where_saved(answer("        self._state = {}\n")) == []
    assert where_saved("def broken(:\n") == ["unparsable"]


def test_copied_state_maps_locals_to_the_attributes_they_copy():
    fn = ast.parse(
        "def f(self):\n"
        "    a = copy.deepcopy(self._state)\n"
        "    b = deepcopy(self._log)\n"
        "    c = copy.copy(self._items)\n"
        "    d = list(self._items)\n"
        "    e = copy.deepcopy(other)\n"
    ).body[0]

    assert copied_state(fn) == {"a": "_state", "b": "_log", "c": "_items"}


def test_commit_design_tells_commit_point_from_copy_on_write_and_other():
    assert commit_design(commit_variant(COPY)) == "commit point"
    assert commit_design(COPY) == "copy-on-write"
    assert commit_design(PLAIN) == "other"
    assert commit_design("def broken(:\n") == "other"


def test_commit_design_needs_the_helper_to_store_the_copied_attribute():
    code = commit_variant(COPY).replace(
        "    def _commit(self, new):\n        self._state = new",
        "    def _commit(self, new):\n        self._log = new",
    )

    assert commit_design(code) == "other"


def test_answers_returns_the_longest_python_block_of_matching_answers(tmp_path, monkeypatch):
    monkeypatch.setattr(commit_counterfactual, "STORE", str(tmp_path))
    rows = [
        "```python\nshort\n```\ntext\n```python\nMARK\ndef undo(self):\n    pass\n```",
        "MARK def undo but no code block",
        "```python\nMARK\ndef undo(self): EXCLUDED\n```",
        "```python\nMARK\nno undo method here\n```",
        "```python\ndef undo(self):\n    pass\n```",
    ]
    c = sqlite3.connect(tmp_path / "harness.sqlite")
    c.execute("create table model_calls (response_text text)")
    c.executemany("insert into model_calls values (?)", [(r,) for r in rows])
    c.commit()
    c.close()

    found = answers("MARK", exclude=("EXCLUDED",))

    assert found == ["MARK\ndef undo(self):\n    pass\n"]
