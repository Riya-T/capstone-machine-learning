"""Does undo fail because composite methods call the class's own public methods?

Post hoc (2026-12-02). Within tasks, the trained writers' programs that our
classifier (`design_classes.py`) calls copy designs score well below the
prompted writer's copy programs. Read side by side, most of the trained
writers' "copy" programs are not copy designs: they copy a collection only
to loop over it while a composite method (consolidate, close_x, move_all)
calls the class's own public state-changing methods (withdraw, deposit).
When the editor makes those public methods undoable, a composite call is
recorded as many calls, and one undo takes back only the last of them.

Subcommands (from harness/scripts, inside WSL, PYTHONPATH=.):

- `observe`: every history-suite eval writer's edited passing programs, split
  by whether some public method calls another public method of the class that
  changes state ("nested"); undo success when a sequence reaches the undo
  change, and the score, within writer and task (paired bootstrap over
  (writer, task) cells). Reads the store only. Needs the 4 eval tasks' files
  from before c066f99 (as for every history-suite eval comparison).
- `prepare`: D's nested programs (seeds 42, 43, 44; passing, edited), at most
  CAP per task in a fixed random order. Each gets two variants that differ
  only in which method the composite methods call. Every public state-changing
  method that another method calls is split into a public method that only
  forwards its arguments and a private method with the original body. In the
  placebo, the composite methods still call the public method (nesting kept);
  in the treatment they call the private one (nesting removed). Both variants
  must pass the task's initial checks. Writes the variants and manifest.json.
- `run`: the editor of --config does the first change of sequence s1 (the
  undo change, on every eval task) once per variant, with the same seed for
  both variants of a program; model answers cached in --store. Resumable.
- `report`: undo success per variant, the paired difference (treatment −
  placebo) with a bootstrap over tasks and an exact sign test on the
  discordant programs, and the hidden undo tests that fail most often.

`--kind privacy` (prepare, run, report) is the second probe. Among programs
that are not nested, those whose state attributes are all private
(`self._x`) get undo far more often than those with public ones. The
population is programs that are not nested and whose state attributes are
all public, from every writer but the prompted one (whose programs are all
private), at most 3 per task. The original is compared with the same
program with a leading underscore added to every state attribute and
nothing else changed.

The comparisons of `run`/`report` were fixed before each run
(docs/progress_report.md, "Why the trained writer's copy programs edit worse").

Usage (from harness/scripts, inside WSL; --kind is nesting, privacy or inline):
    PYTHONPATH=. ../.venv/bin/python nesting_probe.py observe
    PYTHONPATH=. ../.venv/bin/python nesting_probe.py prepare --kind nesting
    PYTHONPATH=. ../.venv/bin/python nesting_probe.py run --kind nesting \
        --config ../configs/rtx5070_hist2_eval.yaml --store /home/pc/nesting_probe/store
    PYTHONPATH=. ../.venv/bin/python nesting_probe.py run --kind nesting --replay
    PYTHONPATH=. ../.venv/bin/python nesting_probe.py report --kind privacy
"""

from __future__ import annotations

import argparse
import ast
import copy
import json
import math
import os
import random
import re
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

from design_classes import classify, mean, source
from diagnostics import load_records

from harness.config import load_config

CONFIG = "../configs/rtx5070_hist2_eval{}.yaml"
WRITERS = {
    "base": [""],
    "prompted": ["_hinted"],
    "D": ["_hist2_rpo_d", "_hist2_rpo_d_s43", "_hist2_rpo_d_s44"],
    "other trained": [
        *("_hist2_r2a", "_hist2_r2a_s43", "_hist2_r2a_s44"),
        *("_hist2_rpo_d_f16", "_hist2_rpo_d_f32"),
        *("_hist2_rpo_d_all3", "_hist2_rpo_d_all3_s43", "_hist2_rpo_d_all3_s44"),
        *("_hist2_rpo_d_all3c", "_hist2_rpo_d_all3c_s43", "_hist2_rpo_d_all3c_s44"),
    ],
    "control": ["_hist2_sft"],
}
TRAINED = ("D", "other trained")
MUTATORS = {
    *("append", "extend", "insert", "pop", "remove", "clear", "update", "setdefault"),
    *("popitem", "discard", "add", "sort", "reverse", "move_to_end"),
}
CAP = 6
SEED = 20261202
ARMS = ("placebo", "treatment")


# --- the nesting feature ------------------------------------------------------


def self_attr(node):
    """The self attribute at the root of self.x[...].y, else None."""
    while isinstance(node, (ast.Subscript, ast.Attribute)):
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "self"
        ):
            return node.attr
        node = node.value
    return None


def mutates(method) -> bool:
    """Whether an AST method directly assigns or mutates a self attribute."""
    for n in ast.walk(method):
        if isinstance(n, (ast.Assign, ast.AugAssign, ast.Delete, ast.AnnAssign)):
            targets = n.targets if isinstance(n, (ast.Assign, ast.Delete)) else [n.target]
            if any(self_attr(t) is not None for t in targets):
                return True
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr in MUTATORS
            and self_attr(n.func.value) is not None
        ):
            return True
    return False


def self_calls(method, names):
    """Calls self.<name>(...) in method, for names among `names`."""
    return [
        n
        for n in ast.walk(method)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "self"
        and n.func.attr in names
    ]


def changing_methods(cls) -> set[str]:
    """Methods that change state, directly or through private helpers."""
    methods = {m.name: m for m in cls.body if isinstance(m, ast.FunctionDef)}
    calls = {name: {c.func.attr for c in self_calls(m, methods)} for name, m in methods.items()}
    memo: dict[str, bool] = {}

    def changes(name, seen=()):
        """Check recursively whether a method or private helper mutates state."""
        if name not in memo:
            if name in seen:
                return False
            memo[name] = mutates(methods[name]) or any(
                changes(c, (*seen, name)) for c in calls[name] if c.startswith("_")
            )
        return memo[name]

    return {name for name in methods if name != "__init__" and changes(name)}


def classes(tree):
    """Return class definitions directly in a module's body."""
    return [n for n in tree.body if isinstance(n, ast.ClassDef)]


def nested(code: str) -> set[str]:
    """Public methods that call another public method of the class which changes state."""
    out = set()
    for cls in classes(ast.parse(code)):
        methods = {m.name: m for m in cls.body if isinstance(m, ast.FunctionDef)}
        public_changing = {n for n in changing_methods(cls) if not n.startswith("_")}
        for name, m in methods.items():
            if not name.startswith("_") and any(
                c.func.attr != name for c in self_calls(m, public_changing)
            ):
                out.add(name)
    return out


# --- observe -------------------------------------------------------------------


def trial_rows(suffixes):
    """(suffix, task, copy label, nested, undo works or None, score) per trial."""
    from harness.registry import load_tasks

    rows = []
    for suf in suffixes:
        path = CONFIG.format(suf)
        if not os.path.exists(path):
            continue
        cfg = load_config(path)
        tasks = load_tasks(cfg.tasks)
        records, programs = load_records(cfg)
        for record in records:
            task = tasks[record.task_id]
            for c in record.candidates:
                if not c.initially_passed or not c.trials:
                    continue
                code = source(programs[c.candidate_id])
                kind, nest, private = classify(code), bool(nested(code)), private_state(code)
                for (seq_id, _rep), steps in c.trials.items():
                    score, undo = 0, None
                    for i, step in enumerate(task.sequence(seq_id).steps, 1):
                        status = steps.get(i)
                        if status is None:
                            break
                        if step.change.kind == "undo":
                            undo = status == "success"
                        if status != "success":
                            break
                        score += 1
                    rows.append((suf, record.task_id, kind, nest, undo, score, private))
    return rows


def boot(diffs, n=20000, seed=SEED):
    """Return a mean difference and its task-resampled 95% interval."""
    rng = random.Random(seed)
    means = sorted(mean([diffs[rng.randrange(len(diffs))] for _ in diffs]) for _ in range(n))
    return mean(diffs), means[int(0.025 * n)], means[int(0.975 * n) - 1]


def within(rows, key, a, b, value):
    """Mean of (mean value of a-rows - mean value of b-rows) over (writer, task)
    cells that have both, with a bootstrap over cells."""
    cells = defaultdict(lambda: ([], []))
    for r in rows:
        v = value(r)
        if v is None:
            continue
        k = key(r)
        if k == a:
            cells[(r[0], r[1])][0].append(float(v))
        elif k == b:
            cells[(r[0], r[1])][1].append(float(v))
    diffs = [mean(x) - mean(y) for x, y in cells.values() if x and y]
    if not diffs:
        return "no cells with both"
    d, lo, hi = boot(diffs)
    return f"{d:+.2f} ({lo:+.2f} to {hi:+.2f}), {len(diffs)} (writer, task) cells"


def observe(_args) -> None:
    """Print stored trial outcomes by writer, design, and nesting status."""
    by_group = {g: trial_rows(s) for g, s in WRITERS.items()}
    print("| Writers | Copy label | Nested | Trials | Undo works, when reached | Mean score |")
    print("|---|---|---|---:|---:|---:|")
    for g, rows in by_group.items():
        for kind in ("plain", "snapshot", "log"):
            for nest in (False, True):
                sel = [r for r in rows if r[2] == kind and r[3] == nest]
                if not sel:
                    continue
                undo = [r[4] for r in sel if r[4] is not None]
                print(
                    f"| {g} | {'copy' if kind == 'snapshot' else kind} | "
                    f"{'yes' if nest else 'no'} | {len(sel)} | {sum(undo)} of {len(undo)} "
                    f"({mean(undo):.0%}) | {mean([r[5] for r in sel]):.2f} |"
                )
    print()
    for g, rows in by_group.items():
        cells = []
        for kind in ("plain", "snapshot"):
            sel = [r for r in rows if r[2] == kind]
            if sel:
                cells.append(f"{kind} {mean([r[3] for r in sel]):.0%} of {len(sel)}")
        print(f"Nested share of trials, {g}: " + ", ".join(cells))
    print()
    trained = [r for g in TRAINED for r in by_group[g]]
    everyone = [r for rows in by_group.values() for r in rows]
    for label, rows in (("D", by_group["D"]), ("trained", trained), ("all writers", everyone)):
        print(f"Nested - not nested, {label}, within writer and task:")
        print("  undo works:", within(rows, lambda r: r[3], True, False, lambda r: r[4]))
        print("  score:     ", within(rows, lambda r: r[3], True, False, lambda r: r[5]))
    print()
    for nest in (False, True):
        sel = [r for r in trained if r[3] == nest]
        print(
            f"Copy - in place, trained, nested={'yes' if nest else 'no'}, score: "
            + within(sel, lambda r: r[2], "snapshot", "plain", lambda r: r[5])
        )
    print()
    print(
        "| Writers | Nested | State attributes | Trials | Undo works, when reached | Mean score |"
    )
    print("|---|---|---|---:|---:|---:|")
    for g, rows in by_group.items():
        for nest in (False, True):
            for private in (True, False):
                sel = [r for r in rows if r[3] == nest and r[6] is private]
                if not sel:
                    continue
                undo = [r[4] for r in sel if r[4] is not None]
                print(
                    f"| {g} | {'yes' if nest else 'no'} | "
                    f"{'all private' if private else 'some public'} | {len(sel)} | "
                    f"{sum(undo)} of {len(undo)} ({mean(undo):.0%}) | "
                    f"{mean([r[5] for r in sel]):.2f} |"
                )
    print()
    for nest in (False, True):
        sel = [r for r in trained if r[3] == nest and r[6] is not None]
        print(f"All private - some public, trained, nested={'yes' if nest else 'no'}:")
        print("  undo works:", within(sel, lambda r: r[6], True, False, lambda r: r[4]))
        print("  score:     ", within(sel, lambda r: r[6], True, False, lambda r: r[5]))
    print()
    print("| Writer | Trials | Not nested and all private | Mean score |")
    print("|---|---:|---:|---:|")
    shares, scores = [], []
    for suf in sorted({r[0] for r in everyone}):
        sel = [r for r in everyone if r[0] == suf]
        shares.append(mean([not r[3] and r[6] is True for r in sel]))
        scores.append(mean([r[5] for r in sel]))
        print(f"| {suf or 'base'} | {len(sel)} | {shares[-1]:.0%} | {scores[-1]:.2f} |")
    ms, mc = mean(shares), mean(scores)
    cov = sum((a - ms) * (b - mc) for a, b in zip(shares, scores, strict=True))
    var = math.sqrt(sum((a - ms) ** 2 for a in shares) * sum((b - mc) ** 2 for b in scores))
    print(f"Correlation over {len(shares)} writers: {cov / var:.2f}")


# --- prepare -------------------------------------------------------------------


def forward_call(fn: ast.FunctionDef, target: str) -> str:
    """Build source for a forwarding call preserving the method's arguments."""
    a = fn.args
    parts = [p.arg for p in (*a.posonlyargs, *a.args)][1:]  # without self
    if a.vararg:
        parts.append("*" + a.vararg.arg)
    parts += [f"{k.arg}={k.arg}" for k in a.kwonlyargs]
    if a.kwarg:
        parts.append("**" + a.kwarg.arg)
    returns = any(
        isinstance(n, ast.Return) and n.value is not None
        for n in ast.walk(fn)
        if not isinstance(n, (ast.FunctionDef, ast.Lambda)) or n is fn
    )
    call = f"self.{target}({', '.join(parts)})"
    return f"return {call}" if returns else call


def variants(code: str):
    """(placebo, treatment, split methods) or None if the program can't be split."""
    tree = ast.parse(code)
    lines = code.split("\n")
    renames = {}  # line index -> list of (col start, col end, new text)
    splits = []  # (method node, private name)
    for cls in classes(tree):
        methods = {m.name: m for m in cls.body if isinstance(m, ast.FunctionDef)}
        public_changing = {n for n in changing_methods(cls) if not n.startswith("_")}
        called = {
            c.func.attr
            for name, m in methods.items()
            for c in self_calls(m, public_changing)
            if c.func.attr != name
        }
        for target in sorted(called):
            fn = methods[target]
            if fn.decorator_list or fn.body[0].lineno == fn.lineno:
                return None
            private = next(
                p for p in (f"_{target}", f"_{target}_impl", f"_{target}_body") if p not in methods
            )
            splits.append((fn, private))
            for name, m in methods.items():
                if name == target:
                    continue
                for c in self_calls(m, {target}):
                    line = c.func.end_lineno - 1
                    end = c.func.end_col_offset
                    renames.setdefault(line, []).append((end - len(target), end, private))
    if not splits:
        return None

    def build(with_renames: bool) -> str:
        """Create a split-method variant, optionally renaming its call sites."""
        out = list(lines)
        if with_renames:
            for i, edits in renames.items():
                text = out[i]
                for start, end, new in sorted(edits, reverse=True):
                    text = text[:start] + new + text[end:]
                out[i] = text
        for fn, private in sorted(splits, key=lambda s: -s[0].lineno):
            body = fn.body
            doc = (
                isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            )
            first = body[1] if doc and len(body) > 1 else body[0]
            head = out[fn.lineno - 1 : body[0].lineno - 1]
            doc_lines = out[body[0].lineno - 1 : body[0].end_lineno] if doc else []
            rest = out[first.lineno - 1 : fn.end_lineno]
            indent = " " * body[0].col_offset
            public = [*head, *doc_lines, indent + forward_call(fn, private)]
            private_head = list(head)
            private_head[0] = private_head[0].replace(f"def {fn.name}(", f"def {private}(", 1)
            out[fn.lineno - 1 : fn.end_lineno] = [*public, "", *private_head, *rest]
        return "\n".join(out)

    placebo, treatment = build(False), build(True)
    if not nested(placebo) or nested(treatment):
        return None
    return placebo, treatment, [private for _, private in splits]


def state_attrs(code: str):
    """(main class, the attributes its __init__ sets on self) or (None, set())."""
    found = [
        c
        for c in classes(ast.parse(code))
        if any(isinstance(m, ast.FunctionDef) and m.name == "__init__" for m in c.body)
    ]
    if not found:
        return None, set()
    cls = max(found, key=lambda c: len(c.body))
    init = next(m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__")
    attrs = set()
    for n in ast.walk(init):
        targets = (
            n.targets
            if isinstance(n, ast.Assign)
            else [n.target]
            if isinstance(n, ast.AnnAssign)
            else []
        )
        attrs |= {
            t.attr
            for t in targets
            if isinstance(t, ast.Attribute)
            and isinstance(t.value, ast.Name)
            and t.value.id == "self"
        }
    return cls, attrs


def private_state(code: str):
    """True if every state attribute is private, False if any is public, None if none."""
    _, attrs = state_attrs(code)
    return all(a.startswith("_") for a in attrs) if attrs else None


def private_variant(code: str):
    """(original, the same with a leading underscore on every state attribute,
    renamed attributes) or None. Only programs whose state attributes are all
    public and that never reach attributes by name (getattr, __dict__)."""
    cls, attrs = state_attrs(code)
    if cls is None or not attrs or any(a.startswith("_") for a in attrs):
        return None
    if re.search(r"\b(getattr|setattr|hasattr|vars)\(|__dict__|__slots__", code):
        return None
    taken = {n.name for n in cls.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))} | {
        t.id
        for n in cls.body
        if isinstance(n, ast.Assign)
        for t in n.targets
        if isinstance(t, ast.Name)
    }
    if any(a in taken or f"_{a}" in taken for a in attrs):
        return None
    lines = code.split("\n")
    edits = defaultdict(list)
    for n in ast.walk(cls):
        if (
            isinstance(n, ast.Attribute)
            and isinstance(n.value, ast.Name)
            and n.value.id == "self"
            and n.attr in attrs
        ):
            end = n.end_col_offset
            edits[n.end_lineno - 1].append((end - len(n.attr), end))
    for i, spans in edits.items():
        text = lines[i]
        for start, end in sorted(spans, reverse=True):
            text = text[:start] + "_" + text[start:end] + text[end:]
        lines[i] = text
    private = "\n".join(lines)
    if private_state(private) is not True or nested(private):
        return None
    return code, private, sorted(attrs)


# --- the inline probe ----------------------------------------------------------


def composed(code: str) -> set[str]:
    """Public methods that call another state-changing method of the class,
    public or private."""
    out = set()
    for cls in classes(ast.parse(code)):
        methods = {m.name: m for m in cls.body if isinstance(m, ast.FunctionDef)}
        changing = changing_methods(cls)
        for name, m in methods.items():
            if not name.startswith("_") and any(
                c.func.attr != name for c in self_calls(m, changing)
            ):
                out.add(name)
    return out


class Unmade(Exception):
    """Raised when a source transformation cannot safely construct a variant."""

    pass


def simple(expr) -> bool:
    """Safe to repeat where the parameter was used: a name, a constant or
    an attribute of one."""
    while isinstance(expr, ast.Attribute):
        expr = expr.value
    return isinstance(expr, (ast.Name, ast.Constant))


PURE = {"len", "sum", "list", "tuple", "sorted", "dict", "set", "str", "int", "float"}
PURE |= {"min", "max", "abs", "any", "all", "bool", "round"}


def pure(expr) -> bool:
    """No side effects: only names, constants, operators and calls of PURE builtins."""
    for n in ast.walk(expr):
        if isinstance(n, (ast.Await, ast.Yield, ast.YieldFrom, ast.NamedExpr)):
            return False
        if isinstance(n, ast.Call) and not (isinstance(n.func, ast.Name) and n.func.id in PURE):
            return False
    return True


def stored_names(stmts) -> set[str]:
    """Return names assigned or deleted by the given statements."""
    return {
        n.id
        for s in stmts
        for n in ast.walk(s)
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del))
    }


class Substitute(ast.NodeTransformer):
    """Substitute call arguments and rename locals in an inlined method body."""

    def __init__(self, args, renames):
        """Keep the parameter -> argument expression map and the local renames."""
        self.args, self.renames = args, renames

    def visit_Name(self, node):
        """Replace loaded arguments and apply any collision-avoidance rename."""
        if isinstance(node.ctx, ast.Load) and node.id in self.args:
            return ast.copy_location(copy.deepcopy(self.args[node.id]), node)
        if node.id in self.renames:
            node.id = self.renames[node.id]
        return node


def call_statement(stmt, changing):
    """(call, assigned name or None) if stmt is `self.m(...)` or
    `x = self.m(...)` for a state-changing m, else (None, None)."""
    value, target = None, None
    if isinstance(stmt, ast.Expr):
        value = stmt.value
    elif (
        isinstance(stmt, ast.Assign)
        and len(stmt.targets) == 1
        and isinstance(stmt.targets[0], ast.Name)
    ):
        value, target = stmt.value, stmt.targets[0].id
    if (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Attribute)
        and isinstance(value.func.value, ast.Name)
        and value.func.value.id == "self"
        and value.func.attr in changing
    ):
        return value, target
    return None, None


def expand(call, target, methods, caller_names):
    """The statements of the called method with its parameters replaced by
    the call's arguments, in place of the call."""
    fn = methods[call.func.attr]
    a = fn.args
    if fn.decorator_list or a.vararg or a.kwarg or a.kwonlyargs or a.posonlyargs:
        raise Unmade("method signature")
    params = [p.arg for p in a.args][1:]
    defaults = dict(zip(params[len(params) - len(a.defaults) :], a.defaults, strict=True))
    if any(isinstance(x, ast.Starred) for x in call.args) or len(call.args) > len(params):
        raise Unmade("call arguments")
    bound = dict(zip(params, call.args, strict=False))
    for k in call.keywords:
        if k.arg is None or k.arg not in params or k.arg in bound:
            raise Unmade("call arguments")
        bound[k.arg] = k.value
    for p in params:
        if p not in bound:
            if p not in defaults:
                raise Unmade("call arguments")
            bound[p] = defaults[p]
    if not all(simple(v) for v in bound.values()):
        raise Unmade("argument is an expression")
    body = [copy.deepcopy(s) for s in fn.body]
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    returns = [
        n
        for s in body
        for n in ast.walk(s)
        if isinstance(n, (ast.Return, ast.FunctionDef, ast.Yield, ast.YieldFrom))
    ]
    last = body[-1] if body and isinstance(body[-1], ast.Return) else None
    if any(n is not last for n in returns):
        raise Unmade("early return")
    if last is not None:
        body = body[:-1]
        value = last.value if last.value is not None else ast.Constant(None)
        if target is not None:
            body.append(ast.Assign([ast.Name(target, ast.Store())], value, lineno=0))
        elif not pure(value):
            body.append(ast.Expr(value))
    elif target is not None:
        body.append(ast.Assign([ast.Name(target, ast.Store())], ast.Constant(None), lineno=0))
    local = stored_names(body) - ({target} if target else set())
    if local & set(params):
        raise Unmade("parameter reassigned")
    arg_names = {n.id for v in bound.values() for n in ast.walk(v) if isinstance(n, ast.Name)}
    taken = caller_names | arg_names
    renames = {}
    for name in sorted(local & taken):
        new = f"{name}_{fn.name.strip('_')}"
        while new in taken:
            new += "_"
        renames[name] = new
        taken.add(new)
    body = [Substitute(bound, renames).visit(s) for s in body]
    return body or [ast.Pass()]


def inline_block(stmts, methods, changing, caller_names, depth=0):
    """Inline state-changing self calls recursively within a statement block."""
    out = []
    for s in stmts:
        call, target = call_statement(s, changing)
        if call is None:
            for field in ("body", "orelse", "finalbody"):
                block = getattr(s, field, None)
                if isinstance(block, list) and block and isinstance(block[0], ast.stmt):
                    setattr(s, field, inline_block(block, methods, changing, caller_names, depth))
            for h in getattr(s, "handlers", []):
                h.body = inline_block(h.body, methods, changing, caller_names, depth)
            out.append(s)
            continue
        if depth > 4:
            raise Unmade("too deep")
        body = expand(call, target, methods, caller_names)
        out.extend(inline_block(body, methods, changing, caller_names, depth + 1))
    return out


def inline_variant(code: str):
    """(placebo of the nesting probe, the original with every call from a
    public method to another state-changing method replaced by that method's
    code, inlined methods) or None.

    Only whole statements `self.m(...)` and `x = self.m(...)` are replaced, in
    the source text; the rest of the program keeps its text. Private
    state-changing helpers that nothing calls any more are removed."""
    pair = variants(code)
    if pair is None:
        return None
    tree = ast.parse(code)
    lines = code.split("\n")
    edits = []  # (first line, last line, new lines)
    inlined = set()
    try:
        for cls in classes(tree):
            methods = {m.name: m for m in cls.body if isinstance(m, ast.FunctionDef)}
            changing = changing_methods(cls)
            for name, m in methods.items():
                if name.startswith("_"):
                    continue
                caller_names = {n.id for n in ast.walk(m) if isinstance(n, ast.Name)}
                for s in ast.walk(m):
                    if not isinstance(s, ast.stmt) or s is m:
                        continue
                    call, target = call_statement(s, changing - {name})
                    if call is None:
                        continue
                    first, last = s.lineno - 1, s.end_lineno - 1
                    after = lines[last][s.end_col_offset :].strip()
                    if lines[first][: s.col_offset].strip() or (after and after[0] != "#"):
                        raise Unmade("statement shares a line")
                    body = expand(call, target, methods, caller_names)
                    body = inline_block(body, methods, changing, caller_names, 1)
                    indent = " " * s.col_offset
                    new = [
                        indent + line
                        for stmt in body
                        for line in ast.unparse(ast.fix_missing_locations(stmt)).split("\n")
                    ]
                    edits.append((first, last, new))
                    inlined.add(call.func.attr)
    except Unmade:
        return None
    if not edits:
        return None
    for first, last, new in sorted(edits, key=lambda e: -e[0]):
        lines[first : last + 1] = new
    text = "\n".join(lines)
    # drop private state-changing helpers that nothing refers to any more
    tree = ast.parse(text)
    drop = []
    for cls in classes(tree):
        refs = {n.attr for n in ast.walk(cls) if isinstance(n, ast.Attribute)}
        for m in cls.body:
            if (
                isinstance(m, ast.FunctionDef)
                and m.name.startswith("_")
                and not m.name.startswith("__")
                and m.name in inlined
                and m.name not in refs
            ):
                drop.append((m.lineno - 1 - len(m.decorator_list), m.end_lineno - 1))
    lines = text.split("\n")
    for first, last in sorted(drop, reverse=True):
        while (
            last + 1 < len(lines)
            and not lines[last + 1].strip()
            and (first == 0 or not lines[first - 1].strip())
        ):
            last += 1
        del lines[first : last + 1]
    text = "\n".join(lines)
    if nested(text) or composed(text):
        return None
    return pair[0], text, sorted(inlined)


KINDS = {
    "nesting": {
        "arms": ARMS,
        "out": "../results/nesting_probe",
        "writers": ("D",),
        "cap": CAP,
        "eligible": lambda code: bool(nested(code)),
        "make": variants,
        "unmade": "cannot split",
    },
    "privacy": {
        "arms": ("original", "private"),
        "out": "../results/privacy_probe",
        "writers": ("base", "D", "other trained", "control"),
        "cap": 3,
        "eligible": lambda code: not nested(code) and private_state(code) is False,
        "make": private_variant,
        "unmade": "cannot rename",
    },
    "inline": {
        "arms": ("placebo", "inlined"),
        "out": "../results/inline_probe",
        "writers": ("D",),
        "cap": CAP,
        "eligible": lambda code: bool(nested(code)),
        "only": "../results/nesting_probe/manifest.json",
        "make": inline_variant,
        "unmade": "cannot inline",
    },
}


def load_manifest(root: Path):
    """(arms, program entries); the nesting probe's manifest is a bare list."""
    data = json.loads((root / "manifest.json").read_text())
    if isinstance(data, list):
        return ARMS, data
    return tuple(data["arms"]), data["programs"]


def prepare(args) -> None:
    """Build, validate, and save eligible control/treatment source variants."""
    from harness.registry import load_tasks
    from harness.sandbox.evaluator import Evaluator
    from harness.sandbox.runner import make_runner

    kind = KINDS[args.kind]
    arms = kind["arms"]
    cfg = load_config(Path(args.config))
    tasks = load_tasks(cfg.tasks)
    only = None
    if kind.get("only"):
        only = {m["candidate"] for m in load_manifest(Path(kind["only"]).parent)[1]}
    found = []
    for suf in (s for g in kind["writers"] for s in WRITERS[g]):
        path = CONFIG.format(suf)
        if not os.path.exists(path):
            continue
        records, programs = load_records(load_config(path))
        for record in records:
            for c in record.candidates:
                if not c.initially_passed or not c.trials:
                    continue
                if only is not None and c.candidate_id not in only:
                    continue
                code = source(programs[c.candidate_id])
                if kind["eligible"](code):
                    blob = programs[c.candidate_id]
                    first = c.trials.get(("s1", 0), {}).get(1)
                    found.append((record.task_id, c.candidate_id, suf, code, blob, first))
    unique = {f[1]: f for f in found}
    order = sorted(unique.values(), key=lambda f: f[1])
    random.Random(SEED).shuffle(order)
    out_dir = Path(args.out or kind["out"])
    runner = make_runner(cfg, owner="nesting-probe")
    runner.ensure_image()
    evaluator = Evaluator(runner, workers=cfg.execution.sandbox_workers)
    per_task, manifest, skipped = Counter(), [], Counter()
    for task_id, cid, suf, code, blob, first in order:
        if per_task[task_id] >= kind["cap"]:
            continue
        made = kind["make"](code)
        if made is None:
            skipped[kind["unmade"]] += 1
            continue
        task = tasks[task_id]
        name = next(iter(blob)) if isinstance(blob, dict) else task.entry_files[0]
        ok = True
        for arm, text in zip(arms, made[:2], strict=True):
            path = out_dir / task_id / cid[:12] / arm / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            check = evaluator.check_initial({name: text.encode()}, task)
            ok &= bool(check.passed)
        if not ok:
            skipped["variant fails the initial checks"] += 1
            continue
        per_task[task_id] += 1
        manifest.append(
            {
                "task": task_id,
                "candidate": cid,
                "writer": suf,
                "file": name,
                "copy_label": classify(code),
                "changed": made[2],
                "stored_s1_step1": first,
            }
        )
    data = {"kind": args.kind, "arms": list(arms), "programs": manifest}
    (out_dir / "manifest.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(f"{len(unique)} distinct eligible programs; {len(manifest)} kept; {dict(per_task)}")
    print(f"left out: {dict(skipped)}")
    print(
        "stored s1 undo-first outcome of the kept originals:",
        dict(Counter(m["stored_s1_step1"] for m in manifest)),
    )


# --- run -----------------------------------------------------------------------


def one_step(editor, evaluator, backend, program, step):
    """design_probe.run_trial for one step, also returning the edited files."""
    from design_probe import failed_tests

    outcome = editor.edit(backend, editor.view(program), step)
    row = {"change": step.change.id, "turns": outcome.turns, "reason": outcome.reason}
    if outcome.status != "done":
        return [row | {"status": outcome.status}], outcome.program
    evaluation = evaluator.check_step(outcome.program, step)
    new = evaluation.new_feature
    failed = failed_tests(new) + failed_tests(evaluation.existing)
    row |= {"status": evaluation.status, "new": f"{new.passed}/{new.total}", "failed": failed}
    return [row], outcome.program


def run(args) -> None:
    """Run one editing step for each saved variant and record the outcomes."""
    import logging

    from harness.collection.editor import Editor
    from harness.models.backends import CachedBackend, derive_seed, make_backend
    from harness.registry import load_tasks
    from harness.sandbox.evaluator import Evaluator
    from harness.sandbox.runner import make_runner
    from harness.store import Store

    logging.basicConfig(level=logging.WARNING)
    cfg = load_config(Path(args.config))
    tasks = load_tasks(cfg.tasks)
    runner = make_runner(cfg, owner="nesting-probe")
    runner.ensure_image()
    evaluator = Evaluator(runner, workers=cfg.execution.sandbox_workers)
    editor = Editor(cfg.editor, evaluator)
    root = Path(args.out or KINDS[args.kind]["out"])
    arms, manifest = load_manifest(root)
    results = root / "trials.jsonl"
    done = {}
    if results.exists():
        for line in results.read_text().splitlines():
            r = json.loads(line)
            done[(r["candidate"], r["arm"])] = r["steps"]
    with Store(Path(args.store)) as store, results.open("a", encoding="utf-8") as out:
        for m in manifest:
            task = tasks[m["task"]]
            s1 = replace(task.sequence("s1"), steps=task.sequence("s1").steps[:1])
            seed = derive_seed(cfg.seed, task.id, m["candidate"], "s1", 0, "nesting-probe")
            for arm in arms:
                # --replay redoes finished trials from the cached answers, only
                # to save the edited programs; it checks they come out the same
                if ((m["candidate"], arm) in done) != bool(args.replay):
                    continue
                path = root / m["task"] / m["candidate"][:12] / arm / m["file"]
                program = {m["file"]: path.read_bytes()}
                backend = CachedBackend(make_backend(cfg.editor.backend, seed), store)
                steps, edited = one_step(editor, evaluator, backend, program, s1.steps[0])
                if edited:
                    # the editor's program after the step, for reading its undo design
                    keep = path.parent / "edited" / m["file"]
                    keep.parent.mkdir(exist_ok=True)
                    keep.write_bytes(edited.get(m["file"], b""))
                if args.replay:
                    same = steps == done[(m["candidate"], arm)]
                    print(
                        f"{m['task']} {m['candidate'][:12]} {arm}: replay same {same}", flush=True
                    )
                    continue
                row = {"task": m["task"], "candidate": m["candidate"], "arm": arm, "steps": steps}
                out.write(json.dumps(row) + "\n")
                out.flush()
                s = steps[0]
                print(
                    f"{m['task']} {m['candidate'][:12]} {arm}: {s['status']} {s.get('new', '')} "
                    f"{','.join(s.get('failed', [])[:3])}",
                    flush=True,
                )


# --- report --------------------------------------------------------------------


def sign_test(b: int, c: int) -> float:
    """Two-sided exact binomial test on the discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * p)


def report(args) -> None:
    """Compare paired variant outcomes and report task-bootstrap estimates."""
    root = Path(args.out or KINDS[args.kind]["out"])
    arms, entries = load_manifest(root)
    control, treated = arms
    manifest = {m["candidate"]: m for m in entries}
    rows = [json.loads(line) for line in (root / "trials.jsonl").read_text().splitlines()]
    works = defaultdict(dict)
    failed = {arm: Counter() for arm in arms}
    statuses = {arm: Counter() for arm in arms}
    for r in rows:
        s = r["steps"][0]
        works[r["candidate"]][r["arm"]] = s["status"] == "success"
        statuses[r["arm"]][s["status"]] += 1
        failed[r["arm"]].update(s.get("failed", []))
    pairs = {c: v for c, v in works.items() if len(v) == 2}
    print(f"Programs with both variants run: {len(pairs)} of {len(manifest)}")
    if not pairs:
        return
    for arm in arms:
        n = sum(v[arm] for v in pairs.values())
        print(f"  {arm}: undo works {n} of {len(pairs)}; {dict(statuses[arm])}")
    stored = Counter(manifest[c]["stored_s1_step1"] for c in pairs)
    print(f"  original programs, stored eval trial of the same step: {dict(stored)}")
    b = sum(v[treated] and not v[control] for v in pairs.values())
    c = sum(v[control] and not v[treated] for v in pairs.values())
    by_task = defaultdict(list)
    for cid, v in pairs.items():
        by_task[manifest[cid]["task"]].append(v[treated] - v[control])
    rng = random.Random(SEED)
    tasks = list(by_task.values())
    boots = sorted(
        mean([x for t in (tasks[rng.randrange(len(tasks))] for _ in tasks) for x in t])
        for _ in range(20000)
    )
    diff = mean([x for t in tasks for x in t])
    print(
        f"{treated} - {control}, share of programs whose undo works: {diff:+.2f} "
        f"(95% over tasks {boots[500]:+.2f} to {boots[19499]:+.2f}); "
        f"discordant {b} for {treated}, {c} for {control}; "
        f"exact sign test p = {sign_test(b, c):.4f}"
    )
    print(
        f"Per task ({treated} - {control}):",
        {t: f"{mean(v):+.2f} ({len(v)})" for t, v in sorted(by_task.items())},
    )
    by_writer = defaultdict(list)
    for cid, v in pairs.items():
        by_writer[manifest[cid]["writer"] or "base"].append((v[control], v[treated]))
    print(
        f"Per writer ({control}, {treated} works):",
        {
            w: f"{sum(a for a, _ in v)}, {sum(t for _, t in v)} of {len(v)}"
            for w, v in sorted(by_writer.items())
        },
    )
    for arm in arms:
        print(f"Most often failed hidden tests, {arm}:")
        for name, k in failed[arm].most_common(8):
            print(f"  {k:3}  {name}")


def main() -> None:
    """Dispatch nesting probe observation, preparation, execution, or report."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("observe")
    for name in ("prepare", "run", "report"):
        p = sub.add_parser(name)
        p.add_argument("--kind", choices=sorted(KINDS), default="nesting")
        p.add_argument("--out", help="default: results/<kind>_probe")
        if name != "report":
            p.add_argument("--config", default="../configs/rtx5070_hist2_eval.yaml")
        if name == "run":
            p.add_argument("--store", default="/home/pc/nesting_probe/store")
            p.add_argument("--replay", action="store_true", help="save finished trials' edits")
    args = parser.parse_args()
    {"observe": observe, "prepare": prepare, "run": run, "report": report}[args.cmd](args)


if __name__ == "__main__":
    main()
