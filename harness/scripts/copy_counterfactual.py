"""A third version of each counterfactual-pairs program: copy-on-write.

counterfactual_pairs.py rewrote the base writer's train-task programs by
Inline Method and Encapsulate Field; the editor's undo worked on 2 of 152
originals and 5 of 151 rewritten versions, and 66 of 85 programs tied. In
the same train collections, programs written after our worked example (all
state in self._state; every public method that changes state makes a deep
copy, changes only the copy and stores it on its last line) got undo in 50
of 219 trials, plain ones in 3 of 197. That comparison is between different
programs. This script makes the copy-on-write design by a mechanical
rewrite of the same programs, so the editor sees each program in three
versions that differ step by step: original -> rewritten (not nested,
private) -> copy (the rewritten version, copy-on-write).

The rewrite (cow_variant), on the rewritten version:
- every state attribute that __init__ sets becomes a key of one dict,
  self._state (set to {} first in __init__);
- every public state-changing method starts with
  `new = copy.deepcopy(self._state)`, reads and changes only `new`, and
  stores `self._state = new` before each return and at its end, so a call
  that raises changes nothing;
- private helper methods get the state as an explicit argument, so inside a
  changing method they read the copy;
- other methods read self._state.
Programs it cannot rewrite safely are left out with the reason (reflection,
generators, nested functions in a changing method, a private helper that
changes state, a public method called inside a changing one, name clashes).
The copy version must pass the task's initial checks.

docs/progress_report.md, "Copy-on-write counterfactual" (planned before the
run).

Subcommands (all paths relative to harness/scripts):

- `prepare`: cow_variant on the rewritten version of every program of
  ../results/counterfactual/manifest.json (made by counterfactual_pairs.py
  prepare); the copy versions that pass the task's initial checks go to
  .../<task>/<candidate[:12]>/copy/ and copy_manifest.json. Needs the
  Docker sandbox.
- `run`: the editor edits each copy version on every sequence with the
  seeds of the original and rewritten versions' trials, appending to
  copy_trials.jsonl; model answers are cached in --store. Resumable; stops
  after --hours.
- `report`: per version, mean score and undo success when reached, the
  planned comparisons (copy - original, copy - rewritten) and the hidden
  undo tests that fail most often.
- `pairs`: preference pairs, copy version against the original, by the
  editor's scores: ../runs/rtx5070_pc/dpo/<--name>.jsonl and
  <--name>_rule.jsonl (the copy version always chosen).

Usage (from harness/scripts, inside WSL):
    PYTHONPATH=. ../.venv/bin/python copy_counterfactual.py prepare
    PYTHONPATH=. ../.venv/bin/python copy_counterfactual.py run --hours 8 \
        --store /home/pc/counterfactual/store
    PYTHONPATH=. ../.venv/bin/python copy_counterfactual.py report
    PYTHONPATH=. ../.venv/bin/python copy_counterfactual.py pairs --name hist2_cow
"""

import argparse
import ast
import hashlib
import json
import logging
import random
import re
import time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from counterfactual_pairs import EDIT_CONFIG, OUT, PAIRS, SEED, leading, pair_row
from design_probe import run_trial
from nesting_probe import changing_methods, mean, nested, sign_test, state_attrs

from harness.config import load_config
from harness.models.parser import render_program

# The three versions of each program, in the order they were made.
ARMS = ("original", "rewritten", "copy")
TRIALS = OUT / "copy_trials.jsonl"  # the editor's trials on the copy versions
MANIFEST = OUT / "copy_manifest.json"  # programs that have a copy version


class Unsafe(Exception):
    """A rewrite does not apply to a program; the message gives the reason."""

    pass


def is_dunder(name: str) -> bool:
    """Whether name is a special method name such as __init__ or __len__."""
    return name.startswith("__") and name.endswith("__")


def self_attr_node(n, attrs) -> bool:
    """Whether node n is self.<a> for an attribute a in attrs."""
    return (
        isinstance(n, ast.Attribute)
        and isinstance(n.value, ast.Name)
        and n.value.id == "self"
        and n.attr in attrs
    )


def names_in(node) -> set[str]:
    """Every variable and argument name used anywhere inside node."""
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.arg):
            out.add(n.arg)
    return out


def cow_variant(code: str) -> str:
    """The copy-on-write version of code (see the module docstring). Raises
    Unsafe with the reason when the rewrite is not safe.

    The rewrite is a text edit at AST source positions, so every line it
    does not touch keeps its text. It runs in three parts: checks that the
    program fits (each failed check raises), the edits collected per line,
    and `import copy` added when the module does not import it."""
    # --- checks on the main class (state_attrs: the largest class with __init__)
    if re.search(r"\b(getattr|setattr|hasattr|vars|super)\(|__dict__|__slots__", code):
        raise Unsafe("reflection or super()")
    if re.search(r"\b(yield|nonlocal|global|async|await)\b", code):
        raise Unsafe("generators, async or scoping statements")
    tree = ast.parse(code)
    cls, attrs = state_attrs(code)
    if cls is None or not attrs:
        raise Unsafe("no state attributes")
    if nested(code):
        raise Unsafe("nested")
    if "_state" in attrs or any(
        isinstance(n, ast.Attribute) and n.attr == "_state" for n in ast.walk(tree)
    ):
        raise Unsafe("already has _state")
    for n in ast.walk(tree):
        if (
            isinstance(n, ast.Attribute)
            and n.attr in attrs
            and not (isinstance(n.value, ast.Name) and n.value.id == "self")
        ):
            raise Unsafe("a state attribute reached through another object")
    method_names = {m.name for m in cls.body if isinstance(m, ast.FunctionDef)}
    for m in cls.body:
        if isinstance(m, ast.FunctionDef) and m.name != "__init__":
            for n in ast.walk(m):
                if (
                    isinstance(n, ast.Attribute)
                    and isinstance(n.ctx, ast.Store)
                    and isinstance(n.value, ast.Name)
                    and n.value.id == "self"
                    and n.attr not in attrs
                    and n.attr not in method_names
                ):
                    raise Unsafe("state set outside __init__")
    # self._items and self.items would both become the key "items"
    keys = {a: a.lstrip("_") or a for a in attrs}
    if len(set(keys.values())) != len(keys):
        raise Unsafe("attribute names clash without underscores")
    if any(
        (isinstance(n, ast.Name) and n.id == "copy" and isinstance(n.ctx, ast.Store))
        or (isinstance(n, ast.alias) and (n.asname or n.name) == "copy" and n.name != "copy")
        or (isinstance(n, ast.ImportFrom) and any((a.asname or a.name) == "copy" for a in n.names))
        for n in ast.walk(tree)
    ):
        raise Unsafe("the name copy is used for something else")
    methods = {}
    for m in cls.body:
        if isinstance(m, ast.AsyncFunctionDef):
            raise Unsafe("async method")
        if isinstance(m, ast.FunctionDef):
            for d in m.decorator_list:
                if isinstance(d, ast.Name) and d.id == "classmethod":
                    raise Unsafe("classmethod")
            methods[m.name] = m
    static = {
        name
        for name, m in methods.items()
        if any(isinstance(d, ast.Name) and d.id == "staticmethod" for d in m.decorator_list)
    }
    # three roles: public changing methods work on `new`, private helpers get
    # the state as an argument, every other method (readers) reads self._state
    changing = changing_methods(cls)
    public_changing = {n for n in changing if not n.startswith("_") or is_dunder(n)}
    helpers = {n for n in methods if n.startswith("_") and not is_dunder(n) and n not in static}
    if changing & helpers:
        raise Unsafe("a private helper changes state")
    readers = {n for n in methods if n not in helpers and n not in public_changing}
    # a method referenced without being called, or a public non-helper method called
    # inside a changing one, would see the old state
    for name, m in methods.items():
        calls = {
            id(c.func)
            for c in ast.walk(m)
            if isinstance(c, ast.Call)
            and isinstance(c.func, ast.Attribute)
            and isinstance(c.func.value, ast.Name)
            and c.func.value.id == "self"
        }
        for n in ast.walk(m):
            if (
                isinstance(n, ast.Attribute)
                and isinstance(n.value, ast.Name)
                and n.value.id == "self"
                and n.attr in methods
            ):
                if id(n) not in calls:
                    raise Unsafe("a method used as a value")
                if name in public_changing and n.attr in (readers | public_changing) - {"__init__"}:
                    raise Unsafe("a public method called inside a changing one")
        if name in public_changing or name in helpers:
            for n in ast.walk(m):
                if n is not m and isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Lambda)):
                    if isinstance(n, ast.Lambda) and name not in helpers:
                        continue  # a lambda in a changing method closes over new
                    raise Unsafe("a nested function")
    # the local that holds the copy: "new", or "new_state" when "new" is taken
    new = "new"
    if any(new in names_in(methods[n]) for n in public_changing):
        new = "new_state"
        if any(new in names_in(methods[n]) for n in public_changing):
            raise Unsafe("names new and new_state taken")
    state = "state"
    if any(state in names_in(methods[n]) for n in helpers):
        raise Unsafe("name state taken in a helper")

    # --- edits, collected first and applied right to left per line so the
    # column offsets of the AST stay valid
    lines = code.split("\n")
    spans = defaultdict(list)  # line index -> (start, end, replacement)
    inserts = defaultdict(list)  # line index -> lines inserted before it
    appends = defaultdict(list)  # line index -> lines inserted after it

    def indent_of(stmt) -> str:
        """The indentation of stmt's first line; Unsafe if it is not alone there."""
        line = lines[stmt.lineno - 1]
        if line[: stmt.col_offset].strip():
            raise Unsafe("a statement shares its line")
        return line[: stmt.col_offset]

    for name, m in methods.items():
        if name in static:
            continue
        if name in public_changing:
            target = new
        elif name in helpers:
            target = state
        else:
            target = "self._state"
        for n in ast.walk(m):
            # self.<attr> -> <target>["<key>"] (in __init__, self._state["<key>"])
            if self_attr_node(n, attrs):
                if n.lineno != n.end_lineno:
                    raise Unsafe("attribute access over several lines")
                if lines[n.lineno - 1][n.col_offset : n.end_col_offset].replace(" ", "") != (
                    f"self.{n.attr}"
                ):
                    raise Unsafe("source positions do not match")
                text = (
                    f'self._state["{keys[n.attr]}"]'
                    if name == "__init__"
                    else (f'{target}["{keys[n.attr]}"]')
                )
                spans[n.lineno - 1].append((n.col_offset, n.end_col_offset, text))
            elif (
                isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)
                and isinstance(n.func.value, ast.Name)
                and n.func.value.id == "self"
                and n.func.attr in helpers
            ):
                # self._helper(...) -> self._helper(<target>, ...)
                f = n.func
                line = lines[f.end_lineno - 1]
                rest = line[f.end_col_offset :]
                if not rest.startswith("("):
                    raise Unsafe("call layout")
                arg = "self._state" if name == "__init__" else target
                sep = "" if not (n.args or n.keywords) else ", "
                at = f.end_col_offset + 1
                spans[f.end_lineno - 1].append((at, at, arg + sep))
        if name in helpers:
            # def _helper(self, ...) -> def _helper(self, state, ...)
            if m.args.posonlyargs or not m.args.args:
                raise Unsafe("helper arguments")
            first = m.args.args[0]
            spans[first.end_lineno - 1].append(
                (first.end_col_offset, first.end_col_offset, f", {state}")
            )
        if name == "__init__":
            body = [
                s
                for s in m.body
                if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))
            ]
            if not body:
                raise Unsafe("empty __init__")
            if body[0].lineno == m.lineno:
                raise Unsafe("one-line __init__")
            inserts[body[0].lineno - 1].append(indent_of(body[0]) + "self._state = {}")
        if name in public_changing:
            # copy first, store the copy before every return and after the last
            # statement (unless it returns or raises)
            body = [
                s
                for s in m.body
                if not (
                    isinstance(s, ast.Expr)
                    and isinstance(s.value, ast.Constant)
                    and isinstance(s.value.value, str)
                )
            ]
            if not body or body[0].lineno == m.lineno:
                raise Unsafe("one-line method")
            ind = indent_of(body[0])
            inserts[body[0].lineno - 1].append(f"{ind}{new} = copy.deepcopy(self._state)")
            for n in ast.walk(m):
                if isinstance(n, ast.Return):
                    inserts[n.lineno - 1].append(f"{indent_of(n)}self._state = {new}")
            last = body[-1]
            if not isinstance(last, (ast.Return, ast.Raise)):
                appends[last.end_lineno - 1].append(f"{ind}self._state = {new}")
    for i, sp in spans.items():
        text = lines[i]
        for start, end, rep in sorted(sp, key=lambda s: (s[0], s[1]), reverse=True):
            text = text[:start] + rep + text[end:]
        lines[i] = text
    out = []
    for i, line in enumerate(lines):
        out.extend(inserts.get(i, []))
        out.append(line)
        out.extend(appends.get(i, []))
    text = "\n".join(out)
    # --- `import copy`, after the module docstring and __future__ imports
    if not any(
        isinstance(n, ast.Import) and any(a.name == "copy" and not a.asname for a in n.names)
        for n in tree.body
    ):
        body = tree.body
        k = 0
        while k < len(body) and (
            (isinstance(body[k], ast.Expr) and isinstance(body[k].value, ast.Constant))
            or (isinstance(body[k], ast.ImportFrom) and body[k].module == "__future__")
        ):
            k += 1
        at = body[k].lineno - 1 if k < len(body) else len(text.split("\n"))
        # line numbers before `at` are unchanged by the edits above only if no
        # insertion happened earlier; the class comes after the imports, so it holds
        tl = text.split("\n")
        tl.insert(at, "import copy")
        text = "\n".join(tl)
    try:
        ast.parse(text)
    except SyntaxError as e:
        raise Unsafe(f"syntax error after rewrite: {e.msg}") from e
    if nested(text):
        raise Unsafe("nested after rewrite")
    return text


def prepare(_args) -> None:
    """Make the copy version of every program of counterfactual_pairs.py's
    manifest; keep those that pass the task's initial checks (written under
    OUT/<task>/<candidate[:12]>/copy/, listed in MANIFEST) and print why the
    rest were left out. Needs the sandbox image (Docker)."""
    from harness.registry import load_tasks
    from harness.sandbox.evaluator import Evaluator
    from harness.sandbox.runner import make_runner

    cfg = load_config(Path(EDIT_CONFIG))
    tasks = load_tasks(cfg.tasks)
    runner = make_runner(cfg, owner="counterfactual")
    runner.ensure_image()
    evaluator = Evaluator(runner, workers=cfg.execution.sandbox_workers)
    programs = json.loads((OUT / "manifest.json").read_text())["programs"]
    kept, skipped = [], Counter()
    for m in programs:
        base = OUT / m["task"] / m["candidate"][:12]
        code = (base / "rewritten" / m["file"]).read_text()
        try:
            text = cow_variant(code)
        except Unsafe as e:
            skipped[str(e)] += 1
            continue
        if not evaluator.check_initial({m["file"]: text.encode()}, tasks[m["task"]]).passed:
            skipped["copy version fails the initial checks"] += 1
            continue
        f = base / "copy" / m["file"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
        kept.append(m)
    data = {"arms": list(ARMS), "seed": SEED, "programs": kept}
    MANIFEST.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(f"copy versions: {len(kept)} of {len(programs)}")
    print("per task:", dict(Counter(m["task"] for m in kept)))
    print("left out:", dict(skipped))


def run(args) -> None:
    """Label the copy versions with the editor for at most args.hours hours."""
    label("copy", MANIFEST, TRIALS, args.hours, args.store)


def label(arm: str, manifest: Path, trials: Path, hours: float, store_dir: str) -> None:
    """Edit the arm's version of every manifest program on both sequences, with
    the seeds of the original and rewritten versions' trials; append to trials.

    One JSON row per (program, sequence): task, candidate, arm, sequence,
    steps and score (changes done before the first failure). Pairs already
    in trials are skipped, so a stopped run resumes; model answers are
    cached in the store at store_dir. Needs the sandbox and the editor model."""
    from harness.collection.editor import Editor
    from harness.models.backends import CachedBackend, derive_seed, make_backend
    from harness.registry import load_tasks
    from harness.sandbox.evaluator import Evaluator
    from harness.sandbox.runner import make_runner
    from harness.store import Store

    logging.basicConfig(level=logging.WARNING)
    cfg = load_config(Path(EDIT_CONFIG))
    tasks = load_tasks(cfg.tasks)
    runner = make_runner(cfg, owner="counterfactual")
    runner.ensure_image()
    evaluator = Evaluator(runner, workers=cfg.execution.sandbox_workers)
    editor = Editor(cfg.editor, evaluator)
    programs = json.loads(manifest.read_text())["programs"]
    done = set()
    if trials.exists():
        for line in trials.read_text().splitlines():
            r = json.loads(line)
            done.add((r["candidate"], r["sequence"]))
    deadline = time.time() + hours * 3600
    with Store(Path(store_dir)) as store, trials.open("a", encoding="utf-8") as out:
        for m in programs:
            if time.time() > deadline:
                print("time budget reached", flush=True)
                break
            task = tasks[m["task"]]
            path = OUT / m["task"] / m["candidate"][:12] / arm / m["file"]
            program = {m["file"]: path.read_bytes()}
            for seq in task.sequences[: cfg.tasks.max_sequences or None]:
                if (m["candidate"], seq.id) in done:
                    continue
                # the same seed as the original and rewritten versions' trials
                seed = derive_seed(cfg.seed, task.id, m["candidate"], seq.id, 0, "counterfactual")
                backend = CachedBackend(make_backend(cfg.editor.backend, seed), store)
                steps = run_trial(editor, evaluator, backend, program, seq)
                for row, step in zip(steps, seq.steps, strict=False):
                    row["kind"] = step.change.kind
                row = {
                    "task": m["task"],
                    "candidate": m["candidate"],
                    "arm": arm,
                    "sequence": seq.id,
                    "steps": steps,
                    "score": leading(steps),
                }
                out.write(json.dumps(row) + "\n")
                out.flush()
                print(
                    f"{m['task']} {m['candidate'][:12]} {arm} {seq.id}: score {row['score']} "
                    + " ".join(s["status"] for s in steps),
                    flush=True,
                )


def load(arms=ARMS, manifest=MANIFEST, extra=(TRIALS,)):
    """Programs of the manifest with every arm edited on the same sequences.

    Reads OUT/trials.jsonl (original and rewritten versions) and each of the
    `extra` trial files that exists. Returns (labelled manifest entries,
    scores: (candidate, arm) -> sequence -> score, steps: (candidate, arm,
    sequence) -> the trial's step rows)."""
    programs = json.loads(manifest.read_text())["programs"]
    rows = [json.loads(x) for x in (OUT / "trials.jsonl").read_text().splitlines()]
    for path in extra:
        if path.exists():
            rows += [json.loads(x) for x in path.read_text().splitlines()]
    scores, steps = defaultdict(dict), {}
    for r in rows:
        scores[(r["candidate"], r["arm"])][r["sequence"]] = r["score"]
        steps[(r["candidate"], r["arm"], r["sequence"])] = r["steps"]
    # every arm has trials, and all arms have the same set of sequences
    labelled = [
        m
        for m in programs
        if all(scores.get((m["candidate"], a)) for a in arms)
        and len({frozenset(scores[(m["candidate"], a)]) for a in arms}) == 1
    ]
    return labelled, scores, steps


def undo_counts(labelled, steps, arm) -> tuple[int, int]:
    """Undo steps that worked, and undo steps reached, for the arm."""
    ids = {m["candidate"] for m in labelled}
    u = [
        s["status"] == "success"
        for (cid, a, _), st in steps.items()
        if cid in ids and a == arm
        for s in st
        if s.get("kind") == "undo"
    ]
    return sum(u), len(u)


def compare(labelled, scores, a, b) -> str:
    """b - a: mean over programs, bootstrap over tasks, sign test.

    a and b are arm names; each program's value is its mean score over
    sequences. Returns one line: the mean difference, its 95% interval from
    20000 resamples of the tasks (seed SEED), the programs better under
    each arm and the ties, and the exact sign test's p-value."""
    va = {m["candidate"]: mean(list(scores[(m["candidate"], a)].values())) for m in labelled}
    vb = {m["candidate"]: mean(list(scores[(m["candidate"], b)].values())) for m in labelled}
    by_task = defaultdict(list)
    for m in labelled:
        by_task[m["task"]].append(vb[m["candidate"]] - va[m["candidate"]])
    ts = list(by_task.values())
    rng = random.Random(SEED)
    # resample whole tasks with replacement; indices 500 and 19499 of the
    # sorted means are the 2.5% and 97.5% points
    boots = sorted(
        mean([x for t in (ts[rng.randrange(len(ts))] for _ in ts) for x in t]) for _ in range(20000)
    )
    up = sum(vb[c] > va[c] for c in va)
    down = sum(va[c] > vb[c] for c in va)
    return (
        f"{mean([x for t in ts for x in t]):+.2f} (95% over {len(ts)} tasks {boots[500]:+.2f} "
        f"to {boots[19499]:+.2f}); {up} programs better {b}, {down} better {a}, "
        f"{len(va) - up - down} ties; exact sign test p = {sign_test(up, down):.4f}"
    )


def report(_args) -> None:
    """Print the copy-on-write results: per version, mean score and undo
    success when reached (programs with all three versions labelled), the
    planned comparisons, and per version the four hidden undo tests that
    fail most often."""
    labelled, scores, steps = load()
    print(f"Programs with all three versions edited on every sequence: {len(labelled)}\n")
    print("| Version | Mean score | Undo works, when reached |")
    print("|---|---:|---:|")
    ids = {m["candidate"] for m in labelled}
    for arm in ARMS:
        ok, reached = undo_counts(labelled, steps, arm)
        sc = mean([mean(list(scores[(c, arm)].values())) for c in ids])
        print(f"| {arm} | {sc:.2f} | {ok} of {reached} |")
    print()
    print("1. Copy - original:", compare(labelled, scores, "original", "copy"))
    print("2. Copy - rewritten:", compare(labelled, scores, "rewritten", "copy"))
    print(
        "   Rewritten - original (these programs):",
        compare(labelled, scores, "original", "rewritten"),
    )
    fails = defaultdict(Counter)
    for (cid, arm, _), st in steps.items():
        if cid in ids:
            for s in st:
                if s.get("kind") == "undo":
                    for t in s.get("failed", []):
                        fails[arm][t] += 1
    for arm in ARMS:
        print(f"Most failed undo tests, {arm}:", fails[arm].most_common(4))


def pairs(args) -> None:
    """Copy version against the original, by the editor's scores:
    <args.name>.jsonl and <args.name>_rule.jsonl in PAIRS."""
    labelled, scores, _ = load()
    write_pairs(args.name, "copy", ("copy_on_write",), labelled, scores)


def write_pairs(name: str, version: str, refactorings, labelled, scores) -> None:
    """One rewritten version against the original, per program: the editor's
    choice (name.jsonl, ties dropped) and the version always chosen
    (name_rule.jsonl).

    version is the arm paired with "original"; refactorings are appended to
    the program's own in each row. The original keeps its candidate id, the
    other side gets the sha256 of its rendered text. Rows have the fields of
    counterfactual_pairs.pair_row; the editor's choice is the side with the
    higher mean score over sequences."""
    from harness.registry import build_writer_prompt, load_tasks, load_template

    cfg = load_config(Path(EDIT_CONFIG))
    tasks = load_tasks(cfg.tasks)
    template = load_template(cfg.writer.prompt_template)
    cf, rule, ties = [], [], 0
    for m in labelled:
        seqs = sorted(scores[(m["candidate"], "original")])
        sides = {}
        for arm in ("original", version):
            body = (OUT / m["task"] / m["candidate"][:12] / arm / m["file"]).read_bytes()
            text = render_program({m["file"]: body})
            per = [[scores[(m["candidate"], arm)][s]] for s in seqs]
            sides[arm] = {
                "text": text,
                "id": m["candidate"]
                if arm == "original"
                else hashlib.sha256(text.encode()).hexdigest(),
                "scores": per,
                "mean": Fraction(sum(x[0] for x in per), len(seqs)),
            }
        base = {
            "task_id": m["task"],
            "prompt": build_writer_prompt(tasks[m["task"]].writer_view(), template),
            "pairing_mode": "counterfactual",
            "strict_subset": False,
            "refactorings": [*m["refactorings"], *refactorings],
        }
        new, old = sides[version], sides["original"]
        rule.append(pair_row(base, new, old, f"{version}_rewrite"))
        if new["mean"] > old["mean"]:
            cf.append(pair_row(base, new, old, "counterfactual"))
        elif old["mean"] > new["mean"]:
            cf.append(pair_row(base, old, new, "counterfactual"))
        else:
            ties += 1
    for file, rows in ((name, cf), (name + "_rule", rule)):
        path = PAIRS / f"{file}.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        print(f"{path}: {len(rows)} pairs")
    n_new = sum(
        1
        for m in labelled
        if mean(list(scores[(m["candidate"], version)].values()))
        > mean(list(scores[(m["candidate"], "original")].values()))
    )
    print(
        f"{len(labelled)} programs; ties {ties}; counterfactual pairs {len(cf)}, "
        f"{n_new} choosing the {version} version"
    )


def main() -> None:
    """Parse the command line and run the chosen subcommand."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare")
    p = sub.add_parser("run")
    p.add_argument("--hours", type=float, default=8.0)
    p.add_argument("--store", default="/home/pc/counterfactual/store")
    p = sub.add_parser("pairs")
    p.add_argument("--name", default="hist2_cow")
    sub.add_parser("report")
    args = parser.parse_args()
    {"prepare": prepare, "run": run, "pairs": pairs, "report": report}[args.cmd](args)


if __name__ == "__main__":
    main()
