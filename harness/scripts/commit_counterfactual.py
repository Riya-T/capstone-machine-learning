"""A fourth version of each copy-on-write program: one commit point.

copy_counterfactual.py gave each counterfactual-pairs program a
copy-on-write version (all state in self._state; each public changing method
works on `new = copy.deepcopy(self._state)` and stores `self._state = new`
before each return and at its end). On the same programs and seeds the
editor's undo worked in 25 of 155 copy trials against 2 of 142 originals.
Reading its answers on the copy versions (post hoc) showed what still
fails: the design leaves one choice, where to save the state, and most
answers save at the top of each method, before the checks that can raise,
so failed calls are recorded.

The rewrite here (commit_variant), on the copy version: one private method

    def _commit(self, new):
        self._state = new

placed after __init__, and every `self._state = new` in a public changing
method replaced by `self._commit(new)`. Nothing else changes, so the
program behaves the same; the state is now stored in one place, reached
only by calls that passed their checks.

docs/progress_report.md, "Commit-point counterfactual" (planned before the
run), then "Commit-pair writer" and "Name control for the commit point".

Subcommands (all paths relative to harness/scripts):

- `prepare`: commit_variant on every copy version of copy_manifest.json;
  the versions that pass the task's initial checks go to
  ../results/counterfactual/<task>/<candidate[:12]>/commit/ and
  commit_manifest.json. With --setter, the same rewrite with the method
  named _set_state (the name control) on the commit manifest's programs,
  into .../setter/ and setter_manifest.json. Needs the Docker sandbox.
- `run`: the editor edits each manifest program's commit (or, with
  --setter, setter) version on every sequence with the seeds of the other
  versions' trials, appending to commit_trials.jsonl (setter_trials.jsonl).
  Model answers are cached in --store. Resumable; stops after --hours.
- `report`: per version, mean score and undo success, the planned
  comparisons L3 and L4 (and N1, N2 when the setter trials exist), and the
  table of where the editor's answers save the state for undo.
- `pairs`: preference pairs, commit version against the original, by the
  editor's scores: ../runs/rtx5070_pc/dpo/<--name>.jsonl and
  <--name>_rule.jsonl.
- `designs`: per writer config, how many of its passing programs are
  commit point, copy-on-write or other (commit_design), the edited
  programs' mean score per design, and its samples with a commit point.
  Reads the store only. With --check, classifies the four rewritten
  versions of the manifest programs instead, as a check of commit_design.

Usage (from harness/scripts, inside WSL):
    PYTHONPATH=. ../.venv/bin/python commit_counterfactual.py prepare
    PYTHONPATH=. ../.venv/bin/python commit_counterfactual.py run --hours 8 \
        --store /home/pc/counterfactual/store
    PYTHONPATH=. ../.venv/bin/python commit_counterfactual.py report
    # the name control
    PYTHONPATH=. ../.venv/bin/python commit_counterfactual.py prepare --setter
    PYTHONPATH=. ../.venv/bin/python commit_counterfactual.py run --setter --hours 4
    # the commit-pair writer's training pairs and the design check
    PYTHONPATH=. ../.venv/bin/python commit_counterfactual.py pairs --name hist2_commit
    PYTHONPATH=. ../.venv/bin/python commit_counterfactual.py designs --check
    PYTHONPATH=. ../.venv/bin/python commit_counterfactual.py designs \
        --writer base=../configs/rtx5070_hist2_eval.yaml \
        --writer commit-pair=../configs/rtx5070_hist2_eval_hist2_commit.yaml
"""

import argparse
import ast
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

from copy_counterfactual import (
    MANIFEST as COPY_MANIFEST,
)
from copy_counterfactual import (
    TRIALS as COPY_TRIALS,
)
from copy_counterfactual import (
    Unsafe,
    compare,
    label,
    load,
    undo_counts,
    write_pairs,
)
from counterfactual_pairs import EDIT_CONFIG, OUT
from nesting_probe import mean, nested, state_attrs

from harness.config import load_config

# The four versions of each program, in the order they were made.
ARMS = ("original", "rewritten", "copy", "commit")
TRIALS = OUT / "commit_trials.jsonl"  # the editor's trials on the commit versions
MANIFEST = OUT / "commit_manifest.json"  # programs that have a commit version
STORE = "/home/pc/counterfactual/store"  # cached editor answers (read by save_table)
# The name control ("Name control for the commit point"): the commit version
# with the method named like a plain setter.
SETTER = "_set_state"
SETTER_ARMS = (*ARMS, "setter")
SETTER_TRIALS = OUT / "setter_trials.jsonl"
SETTER_MANIFEST = OUT / "setter_manifest.json"


def is_docstring(s) -> bool:
    """Whether the statement `s` is a bare constant expression (a docstring)."""
    return isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)


def commit_variant(code: str, method: str = "_commit") -> str:
    """The commit-point version of a copy-on-write program (see the module
    docstring), its method named `method`. Raises Unsafe with the reason
    when it does not apply.

    code is the copy version's source; the result is the same text with
    every `self._state = new` outside __init__ replaced by
    `self.<method>(new)` and the method itself inserted after __init__."""
    if method in code:
        raise Unsafe(f"name {method} taken")
    # a copy version keeps all of its state in the one attribute self._state
    cls, attrs = state_attrs(code)
    if cls is None or set(attrs) != {"_state"}:
        raise Unsafe("not a copy version")
    methods = {m.name: m for m in cls.body if isinstance(m, ast.FunctionDef)}
    init = methods.get("__init__")
    if init is None:
        raise Unsafe("no __init__")
    lines = code.split("\n")
    stores = 0
    for name, m in methods.items():
        if name == "__init__":
            continue
        # the copy pattern: the method's first statement is
        # `<name> = copy.deepcopy(self._state)`; only that local may be stored
        body = [s for s in m.body if not is_docstring(s)]
        first = body[0] if body else None
        copy_var = None
        if (
            isinstance(first, ast.Assign)
            and len(first.targets) == 1
            and isinstance(first.targets[0], ast.Name)
            and ast.unparse(first.value) == "copy.deepcopy(self._state)"
        ):
            copy_var = first.targets[0].id
        for n in ast.walk(m):
            if not isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
                continue
            targets = n.targets if isinstance(n, ast.Assign) else [n.target]
            if not any(ast.unparse(t) == "self._state" for t in targets):
                continue
            # every store of the whole state must be exactly `self._state = <copy>`
            # on a line of its own, so the text edit below replaces just that line
            if (
                copy_var is None
                or not isinstance(n, ast.Assign)
                or len(n.targets) != 1
                or not (isinstance(n.value, ast.Name) and n.value.id == copy_var)
                or n.lineno != n.end_lineno
            ):
                raise Unsafe("state stored outside the copy pattern")
            line = lines[n.lineno - 1]
            if line[: n.col_offset].strip() or line[n.end_col_offset :].strip():
                raise Unsafe("a statement shares its line")
            lines[n.lineno - 1] = line[: n.col_offset] + f"self.{method}({copy_var})"
            stores += 1
    if not stores:
        raise Unsafe("no state stored by a public method")
    # insert the commit method right after __init__, with the class's own
    # indentation step (taken from __init__'s first statement)
    init_body = [s for s in init.body if not is_docstring(s)]
    step = init_body[0].col_offset - init.col_offset
    ind = " " * init.col_offset
    lines[init.end_lineno : init.end_lineno] = [
        "",
        f"{ind}def {method}(self, new):",
        f"{ind}{' ' * step}self._state = new",
    ]
    text = "\n".join(lines)
    try:
        ast.parse(text)
    except SyntaxError as e:
        raise Unsafe(f"syntax error after rewrite: {e.msg}") from e
    if nested(text):
        raise Unsafe("nested after rewrite")
    return text


def prepare(args) -> None:
    """The commit versions from the copy versions; with --setter, the setter
    versions (the same rewrite, the method named SETTER) of the programs
    that have a commit version.

    Writes each version that passes the task's initial checks under
    OUT/<task>/<candidate[:12]>/<arm>/ and the kept programs to MANIFEST
    (SETTER_MANIFEST); prints how many were kept and why the rest were left
    out. Needs the sandbox image (Docker)."""
    from harness.registry import load_tasks
    from harness.sandbox.evaluator import Evaluator
    from harness.sandbox.runner import make_runner

    cfg = load_config(Path(EDIT_CONFIG))
    tasks = load_tasks(cfg.tasks)
    runner = make_runner(cfg, owner="counterfactual")
    runner.ensure_image()
    evaluator = Evaluator(runner, workers=cfg.execution.sandbox_workers)
    if args.setter:
        arm, method, arms, source, out = "setter", SETTER, SETTER_ARMS, MANIFEST, SETTER_MANIFEST
    else:
        arm, method, arms, source, out = "commit", "_commit", ARMS, COPY_MANIFEST, MANIFEST
    data = json.loads(source.read_text())
    kept, skipped = [], Counter()
    for m in data["programs"]:
        base = OUT / m["task"] / m["candidate"][:12]
        try:
            text = commit_variant((base / "copy" / m["file"]).read_text(), method)
        except Unsafe as e:
            skipped[str(e)] += 1
            continue
        if not evaluator.check_initial({m["file"]: text.encode()}, tasks[m["task"]]).passed:
            skipped[f"{arm} version fails the initial checks"] += 1
            continue
        f = base / arm / m["file"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
        kept.append(m)
    out.write_text(
        json.dumps({**data, "arms": list(arms), "programs": kept}, indent=1), encoding="utf-8"
    )
    print(f"{arm} versions: {len(kept)} of {len(data['programs'])}")
    print("left out:", dict(skipped))


def run(args) -> None:
    """Label the commit (or, with --setter, setter) versions with the editor,
    by copy_counterfactual.label, for at most args.hours hours."""
    if args.setter:
        label("setter", SETTER_MANIFEST, SETTER_TRIALS, args.hours, args.store)
    else:
        label("commit", MANIFEST, TRIALS, args.hours, args.store)


def is_save(n) -> bool:
    """Whether node n saves for undo: self.<attr>.append(...) or .push(...),
    not on a redo stack (an attribute with "redo" in its name)."""
    return (
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr in ("append", "push")
        and isinstance(n.func.value, ast.Attribute)
        and isinstance(n.func.value.value, ast.Name)
        and n.func.value.value.id == "self"
        and "redo" not in n.func.value.attr
    )


def is_store(n) -> bool:
    """Whether node n stores the whole state: an assignment to self._state."""
    return isinstance(n, ast.Assign) and any(ast.unparse(t) == "self._state" for t in n.targets)


def self_call(n, names) -> str | None:
    """The method name if node n is a call self.<name>(...) with name in
    `names`, else None."""
    if (
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "self"
        and n.func.attr in names
    ):
        return n.func.attr
    return None


def where_saved(code: str) -> list[str]:
    """For each public method of the answer that works on a deep copy, where
    the state is saved for undo: before a check that raises, after the
    checks and before the store (the place that works), after the store (it
    saves the new state), or not at all. A private method that saves counts
    at the line that calls it; one that saves and stores counts by its own
    order.

    Returns one label per such method, over every top-level class, or
    ["unparsable"] when the code does not parse. Methods that copy the state
    but neither save nor store add no label."""
    out = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return ["unparsable"]
    for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
        fns = {n.name: n for n in cls.body if isinstance(n, ast.FunctionDef)}
        helpers = {}  # private method -> its own order: "old", "new" or "save only"
        for name, fn in fns.items():
            if not name.startswith("_") or name.startswith("__"):
                continue
            saves = [n.lineno for n in ast.walk(fn) if is_save(n)]
            st = [n.lineno for n in ast.walk(fn) if is_store(n)]
            if saves and st:
                helpers[name] = "old" if min(saves) < min(st) else "new"
            elif saves:
                helpers[name] = "save only"
            elif st:
                helpers[name] = "store only"
        # public methods that work on a deep copy of the whole state
        for name, fn in fns.items():
            if name.startswith("_"):
                continue
            nodes = list(ast.walk(fn))
            if not any(
                isinstance(n, ast.Call) and ast.unparse(n) == "copy.deepcopy(self._state)"
                for n in nodes
            ):
                continue
            raises = [n.lineno for n in nodes if isinstance(n, ast.Raise)]
            # saves: (line, helper kind or None for a direct save); stores: lines
            saves, stores = [], []
            for n in nodes:
                if is_save(n):
                    saves.append((n.lineno, None))
                elif is_store(n):
                    stores.append(n.lineno)
                elif (h := self_call(n, helpers)) is not None:
                    kind = helpers[h]
                    if kind in ("old", "new", "store only"):
                        stores.append(n.lineno)
                    if kind != "store only":
                        saves.append((n.lineno, kind))
            if not saves:
                if stores:
                    out.append("no save")
                continue
            # judged by the first save: before the last raise means a call that
            # fails is still recorded; after a store means the new state is saved
            line, kind = min(saves)
            if raises and line < max(raises):
                out.append("before a check that raises")
            elif kind == "new" or (kind in (None, "save only") and stores and line > min(stores)):
                out.append("after the store (saves the new state)")
            else:
                out.append("after the checks, before the store")
    return out


def answers(marker: str, exclude: tuple[str, ...] = ()) -> list[str]:
    """The code of the cached editor answers in STORE (opened read-only) that
    contain `marker` and an undo method and none of `exclude`: per answer,
    its longest ```python block (answers without one are skipped)."""
    c = sqlite3.connect(f"file:{STORE}/harness.sqlite?mode=ro", uri=True)
    texts = [r[0] for r in c.execute("select response_text from model_calls")]
    c.close()
    out = []
    for t in texts:
        if marker not in t or "def undo" not in t or any(x in t for x in exclude):
            continue
        blocks = re.findall(r"```python[^\n]*\n(.*?)```", t, re.S)
        if blocks:
            out.append(max(blocks, key=len))
    return out


def save_table() -> None:
    """Print a Markdown table: per version (copy, commit, setter), the number
    of cached answers with an undo method and how their copying methods are
    labelled by where_saved (count and share). A version without answers in
    the store gets no row. Each version's answers are found by a line only
    its program has (the copy rows exclude answers on the commit versions)."""
    print("Where the editor saves the state, per public method that works on a copy")
    print("(cached answers with an undo method, post hoc for copy, planned for commit):\n")
    kinds = [
        "before a check that raises",
        "after the checks, before the store",
        "after the store (saves the new state)",
        "no save",
    ]
    print("| Version | Answers | " + " | ".join(kinds) + " |")
    print("|---|---:|" + "---:|" * len(kinds))
    for arm, marker, exclude in (
        ("copy", "new = copy.deepcopy(self._state)", ("_commit(", f"{SETTER}(")),
        ("commit", "self._commit(", ()),
        ("setter", f"def {SETTER}(self, new):", ()),  # the rewrite's own line
    ):
        codes = answers(marker, exclude)
        if not codes:
            continue
        c = Counter(k for code in codes for k in where_saved(code))
        total = sum(c[k] for k in kinds) or 1
        cells = [f"{c[k]} ({c[k] / total:.0%})" for k in kinds]
        print(f"| {arm} | {len(codes)} | " + " | ".join(cells) + " |")


def pairs(args) -> None:
    """Commit version against the original, by the editor's scores (as the
    copy pairs): hist2_commit.jsonl, and hist2_commit_rule.jsonl."""
    labelled, scores, _ = load(ARMS, MANIFEST, (COPY_TRIALS, TRIALS))
    write_pairs(args.name, "commit", ("copy_on_write", "commit_point"), labelled, scores)


def self_attr(n) -> str | None:
    """The attribute name if node n is exactly self.<name>, else None."""
    if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self":
        return n.attr
    return None


def copied_state(fn) -> dict[str, str]:
    """Local name -> state attribute, for `x = copy.deepcopy(self.a)` in fn
    (also deepcopy(...) and copy.copy(...))."""
    out = {}
    for n in ast.walk(fn):
        if (
            isinstance(n, ast.Assign)
            and len(n.targets) == 1
            and isinstance(n.targets[0], ast.Name)
            and isinstance(n.value, ast.Call)
            and n.value.args
            and ast.unparse(n.value.func) in ("copy.deepcopy", "deepcopy", "copy.copy")
            and (a := self_attr(n.value.args[0])) is not None
        ):
            out[n.targets[0].id] = a
    return out


def commit_design(code: str) -> str:
    """One of "commit point", "copy-on-write" or "other". Copy-on-write: a public
    method copies a state attribute into a local (x = copy.deepcopy(self.a))
    and stores the local back (self.a = x, directly or through a private
    method). Commit point: copy-on-write, and every such store goes through a
    private method, none in a public method.

    The first class (in ast.walk order) with a copy that is stored back
    decides; unparsable code is "other"."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return "other"
    for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
        fns = {n.name: n for n in cls.body if isinstance(n, ast.FunctionDef)}
        private = {k: v for k, v in fns.items() if k.startswith("_") and not k.startswith("__")}
        # stored: some copy is stored back; direct: some public method does it itself
        stored, direct = False, False
        for name, fn in fns.items():
            if name.startswith("_") or not (copies := copied_state(fn)):
                continue
            for n in ast.walk(fn):
                if (
                    isinstance(n, ast.Assign)
                    and isinstance(n.value, ast.Name)
                    and n.value.id in copies
                ):
                    # `self.a = x` where x is a copy of self.a
                    if any(self_attr(t) == copies[n.value.id] for t in n.targets):
                        stored = direct = True
                elif (h := self_call(n, private)) is not None and any(
                    isinstance(a, ast.Name) and a.id in copies for a in n.args
                ):
                    # `self._h(x)` where the private method assigns a copied attribute
                    helper_stores = {
                        self_attr(t)
                        for m in ast.walk(private[h])
                        if isinstance(m, ast.Assign)
                        for t in m.targets
                    }
                    stored |= bool(helper_stores & set(copies.values()))
        if stored:
            return "copy-on-write" if direct else "commit point"
    return "other"


def designs(args) -> None:
    """Share of each writer's passing programs per commit_design (planned
    before the commit-pair writer's run), and the edited programs' mean
    score per design.

    args.writer: "label=config path" strings, one table row each. Columns:
    passing programs (initially passed), count and share per design, mean
    score (over sequences and reps) of the edited programs per design with
    their number, and how many of all the writer's programs have a commit
    point. With args.check, prints the design counts of the manifest
    programs' four versions instead."""
    from design_classes import source
    from diagnostics import scored_programs

    if args.check:  # the rewritten versions themselves, as a check of commit_design
        data = json.loads(MANIFEST.read_text())
        for arm in ARMS:
            c = Counter(
                commit_design((OUT / m["task"] / m["candidate"][:12] / arm / m["file"]).read_text())
                for m in data["programs"]
            )
            print(f"{arm}: {dict(c)}")
        return
    kinds = ("commit point", "copy-on-write", "other")
    print(
        "| Writer | Passing programs | "
        + " | ".join(kinds)
        + " | Mean score per design | All samples with a commit point |"
    )
    print("|---|---:|" + "---:|" * len(kinds) + "---|---:|")
    for spec in args.writer:
        label_, path = spec.split("=", 1)
        scores, records, programs = scored_programs(load_config(Path(path)))
        # n: passing programs per design; edited: mean scores per design;
        # written: every program (passing or not), by whether it has a commit point
        n, edited = Counter(), {k: [] for k in kinds}
        written = Counter()
        for record in records:
            for c in record.candidates:
                kind = commit_design(source(programs[c.candidate_id]))
                written[kind == "commit point"] += 1
                if not c.initially_passed:
                    continue
                n[kind] += 1
                reps = scores[record.task_id].get(c.candidate_id)
                if reps is not None:
                    edited[kind].append(mean([mean(r) for r in reps]))
        total = sum(n.values()) or 1
        cells = [f"{n[k]} ({n[k] / total:.0%})" for k in kinds]
        per = ", ".join(f"{k} {mean(v):.2f} ({len(v)})" for k, v in edited.items() if v)
        all_n = sum(written.values())
        print(
            f"| {label_} | {sum(n.values())} | "
            + " | ".join(cells)
            + f" | {per} | {written[True]} of {all_n} |"
        )


def report(_args) -> None:
    """Print the commit-point results: per version, mean score and undo
    success when reached (on programs with all four versions labelled), the
    comparisons L3 (commit - copy) and L4 (commit - original), the name
    control when its trials exist, and the save table."""
    labelled, scores, steps = load(ARMS, MANIFEST, (COPY_TRIALS, TRIALS))
    print(f"Programs with all four versions edited on every sequence: {len(labelled)}\n")
    print("| Version | Mean score | Undo works, when reached |")
    print("|---|---:|---:|")
    ids = {m["candidate"] for m in labelled}
    for arm in ARMS:
        ok, reached = undo_counts(labelled, steps, arm)
        sc = mean([mean(list(scores[(c, arm)].values())) for c in ids])
        print(f"| {arm} | {sc:.2f} | {ok} of {reached} |")
    print()
    print("L3. Commit - copy:", compare(labelled, scores, "copy", "commit"))
    print("L4. Commit - original:", compare(labelled, scores, "original", "commit"))
    print()
    if SETTER_TRIALS.exists():
        setter_report()
        print()
    save_table()


def setter_report() -> None:
    """Print the name control, on the programs with all five versions: the
    copy, commit and setter rows and the comparisons N1 and N2."""
    labelled, scores, steps = load(
        SETTER_ARMS, SETTER_MANIFEST, (COPY_TRIALS, TRIALS, SETTER_TRIALS)
    )
    print(
        f"Name control: programs with all five versions edited on every sequence: {len(labelled)}"
    )
    print()
    print("| Version | Mean score | Undo works, when reached |")
    print("|---|---:|---:|")
    ids = {m["candidate"] for m in labelled}
    for arm in ("copy", "commit", "setter"):
        ok, reached = undo_counts(labelled, steps, arm)
        sc = mean([mean(list(scores[(c, arm)].values())) for c in ids])
        print(f"| {arm} | {sc:.2f} | {ok} of {reached} |")
    print()
    print("N1. Setter - commit:", compare(labelled, scores, "commit", "setter"))
    print("N2. Setter - copy:", compare(labelled, scores, "copy", "setter"))


def main() -> None:
    """Parse the command line and run the chosen subcommand."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--setter", action="store_true", help="the name control's versions")
    p = sub.add_parser("run")
    p.add_argument("--hours", type=float, default=8.0)
    p.add_argument("--store", default=STORE)
    p.add_argument("--setter", action="store_true", help="label the name control's versions")
    sub.add_parser("report")
    p = sub.add_parser("pairs")
    p.add_argument("--name", default="hist2_commit")
    p = sub.add_parser("designs")
    p.add_argument("--writer", action="append", default=[], help="label=config")
    p.add_argument("--check", action="store_true", help="classify the rewritten versions")
    args = parser.parse_args()
    cmds = {"prepare": prepare, "run": run, "report": report, "pairs": pairs, "designs": designs}
    cmds[args.cmd](args)


if __name__ == "__main__":
    main()
