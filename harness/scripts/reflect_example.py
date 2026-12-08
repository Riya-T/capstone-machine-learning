"""Have the editor's model write the design hint, from its own failures.

The history suite's train collections showed three quarters of the writer's
samples a worked example that we wrote, after a probe had shown that the
editor adds undo to a program that keeps a copy of its state and not to
the writer's usual one (configs/rtx5070_hist_train_hints2.yaml). This
script takes that step out of our hands. The frozen 14B model (the editor's
model) is shown programs of the train tasks drawn with the plain prompt
(the three train collections' samples that got no example). For each
program it sees the first change of one sequence, the editor's attempt as
a diff when it failed, and how many of the change's hidden tests passed.
Tasks where the same first change worked for one plain program and failed
for another come first, in a fixed shuffle, up to a prompt budget. It is
asked for a design rule and a small example class for a made-up
specification, the form of our example, naming no task, class, change or
undo.

An answer is accepted when its hint has one Python example that parses and
defines a class, and names no task id, no class of the programs shown and
not "undo". Answers are cached in --log-dir, so a rerun repeats them. With
--skip k, the (k+1)-th accepted answer is used (the dev gate's fallback).
The accepted hint goes to results/reflect/hint.md and into the two configs
the run uses: rtx5070_hist_dev_reflect.yaml (the dev gate) and
rtx5070_hist_train_reflect.yaml (the train collection). Fixed before the
run: docs/progress_report.md, "A design the system finds itself".

Usage (from harness/scripts, inside WSL):
    PYTHONPATH=. ../.venv/bin/python reflect_example.py --dry-run
    PYTHONPATH=. ../.venv/bin/python reflect_example.py --skip 0
    PYTHONPATH=. ../.venv/bin/python reflect_example.py \
        --gate ../configs/rtx5070_hist_dev_reflect.yaml
"""

import argparse
import ast
import difflib
import json
import random
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import yaml

from harness.collection.collect import Keys, sandbox_owner
from harness.config import load_config
from harness.registry import build_writer_prompt, load_tasks, load_template, prompt_version
from harness.sandbox.runner import make_runner
from harness.store import Store, TrialKey

CONFIGS = Path("../configs")
COLLECTIONS = (
    "rtx5070_hist_train_hints2",
    "rtx5070_hist_train_hints2_f16",
    "rtx5070_hist_train_hints2_f32",
)
MODEL = "qwen2.5-coder:14b-instruct"
OLLAMA = "http://localhost:11434/api/chat"
SHUFFLE_SEED = 20261202
BUDGET = 36000  # characters of cases in the prompt, about 11000 tokens
MAX_LINES = 140  # longer programs are left out
MAX_ATTEMPTS = 8
GATE = 0.15  # dev gate: share of hinted samples passing the initial checks

PROMPT = """\
A code-writing model (the writer) writes Python classes from \
specifications. Later, another model (the editor) is asked to make a \
series of changes to each class, and hidden tests check every change. \
Below are classes the writer wrote, with no advice on design, and the \
first change the editor was asked to make to each. For some the change \
worked. For others it failed, and you see the editor's attempt as a diff \
and how many of the change's hidden tests passed.

{cases}

Work out what about a class's design made the editor's changes succeed or \
fail, and turn it into advice for the writer, so that the editor's later \
changes succeed more often. The writer will not see the change requests, \
so the advice must be about how to write a class, not about any \
particular change.

Answer in exactly two sections.

## Analysis
A few sentences on why the changes failed or worked.

## Hint
Text that will be added to the writer's prompt as a "Design" section, for \
every specification. It must:
- start with one paragraph of instructions to the writer on how to write \
the class ("Write the class ...");
- then show one complete, small example class in a ```python block, for a \
made-up specification that differs from every class above (other names, \
another domain);
- show only the design: the example implements just its own small \
specification and adds no method that specification does not ask for;
- not mention any of the classes or change requests above, and not use the \
word "undo".
"""


@dataclass(frozen=True)
class Case:
    """One writer program and first edit request used to elicit a design hint."""

    task_id: str
    collection: str
    candidate_id: str
    sequence_id: str
    request: str
    program: str
    worked: bool
    detail: str  # test counts and, for a failure, the editor's attempt as a diff


def program_text(files: dict[str, bytes]) -> str:
    """Render task files as a deterministic, labeled source listing."""
    return "\n".join(
        f"# file: {path}\n{files[path].decode('utf-8')}" for path in sorted(files)
    ).rstrip()


def samples_of(cfg, store, keys, task):
    """The task's writer samples under the config, each with its design hint."""
    template = load_template(cfg.writer.prompt_template)
    prompt = build_writer_prompt(task.writer_view(), template)
    hints = cfg.writer.design_hints or ("",)
    samples = store.candidates(
        task.id, prompt_version(prompt), keys.writer, limit=cfg.writer.samples_per_task
    )
    return [(s, hints[(cfg.writer.first_sample + s.key.sample_idx) % len(hints)]) for s in samples]


def opened(path: Path):
    """Load a config, its existing sandbox identity, and its task registry."""
    cfg = load_config(path)
    image_id = make_runner(cfg, owner=sandbox_owner(cfg)).existing_image_id()
    if image_id is None:
        raise SystemExit("sandbox image not found; results are keyed by its id")
    return cfg, Keys.of(cfg, image_id), load_tasks(cfg.tasks)


def gate(path: Path) -> float:
    """Share of the hinted samples that pass the initial checks."""
    cfg, keys, tasks = opened(path)
    hinted = passed = 0
    with Store(cfg.runs_dir) as store:
        for task_id in sorted(tasks):
            task = tasks[task_id]
            for sample, hint in samples_of(cfg, store, keys, task):
                if not hint.strip():
                    continue
                hinted += 1
                cid = sample.candidate_id
                check = cid and store.get_initial_check(
                    task.id, task.task_version, cid, keys.sandbox
                )
                passed += bool(check and check.passed)
    print(f"dev gate: {passed} of {hinted} hinted samples pass the initial checks")
    return passed / hinted if hinted else 0.0


def first_change_cases(name: str) -> list[Case]:
    """Every plain-prompt passing program's first change, per sequence."""
    cfg, keys, tasks = opened(CONFIGS / f"{name}.yaml")
    cases = []
    with Store(cfg.runs_dir) as store:
        for task_id in sorted(tasks):
            task = tasks[task_id]
            seen = set()
            for sample, hint in samples_of(cfg, store, keys, task):
                cid = sample.candidate_id
                if hint.strip() or cid is None or cid in seen:
                    continue
                seen.add(cid)
                check = store.get_initial_check(task.id, task.task_version, cid, keys.sandbox)
                if not (check and check.passed):
                    continue
                files = store.get_blob(cid)
                text = program_text(files)
                if text.count("\n") + 1 > MAX_LINES:
                    continue
                for sequence in task.sequences:
                    trial = TrialKey(task.id, task.task_version, cid, sequence.id, 0, keys.editor)
                    steps = [s for s in store.trial_steps(trial) if s.step == 1]
                    if not steps or steps[0].status == "infra_error":
                        continue
                    step = steps[0]
                    worked = step.status == "success"
                    if step.new_total is None:
                        counts = f"no tests run; the editor stopped: {step.end_reason}"
                    else:
                        counts = (
                            f"hidden tests of the change passed: {step.new_pass} of "
                            f"{step.new_total}; earlier tests still passing: "
                            f"{step.existing_pass} of {step.existing_total}"
                        )
                    if worked:
                        detail = f"Result: the change worked ({counts})."
                    elif step.output_blob is None:
                        detail = f"Result: the change failed; no program came back ({counts})."
                    else:
                        after = program_text(store.get_blob(step.output_blob))
                        diff = "\n".join(
                            difflib.unified_diff(
                                text.splitlines(),
                                after.splitlines(),
                                "before",
                                "after",
                                n=1,
                                lineterm="",
                            )
                        )
                        detail = (
                            f"Result: the change failed ({counts}). "
                            f"The editor's attempt:\n```diff\n{diff}\n```"
                        )
                    cases.append(
                        Case(
                            task.id,
                            name,
                            cid,
                            sequence.id,
                            sequence.steps[0].change.request.strip(),
                            text,
                            worked,
                            detail,
                        )
                    )
    return cases


def pick(cases: list[Case]) -> list[Case]:
    """Per task and sequence, a program whose first change failed and one whose
    first change worked; tasks with both first, in a fixed shuffle; then
    failures alone. Each task once, until the budget is used."""
    by_key: dict[tuple[str, str], dict[bool, Case]] = {}
    for case in cases:
        by_key.setdefault((case.task_id, case.sequence_id), {}).setdefault(case.worked, case)
    keys = sorted(by_key)
    random.Random(SHUFFLE_SEED).shuffle(keys)
    contrast = [k for k in keys if len(by_key[k]) == 2]
    failed = [k for k in keys if False in by_key[k] and k not in contrast]
    chosen, tasks, used = [], set(), 0
    for key in contrast + failed:
        if key[0] in tasks:
            continue
        group = [by_key[key][w] for w in (False, True) if w in by_key[key]]
        size = sum(len(c.program) + len(c.detail) + len(c.request) for c in group)
        if used + size > BUDGET:
            continue
        chosen.extend(group)
        tasks.add(key[0])
        used += size
    return chosen


def render(cases: list[Case]) -> str:
    """Format selected failures as model-readable design examples."""
    parts = []
    for i, case in enumerate(cases, 1):
        parts.append(
            f"### Example {i}\n\nThe writer's class:\n```python\n{case.program}\n```\n\n"
            f"The editor's first change request:\n\n{case.request}\n\n{case.detail}"
        )
    return "\n\n".join(parts)


def ask(prompt: str, seed: int) -> str:
    """Request a seeded design-hint response from the configured local model."""
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"num_ctx": 16384, "temperature": 0.7, "seed": seed, "num_predict": 2048},
    }
    request = urllib.request.Request(
        OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=1800) as response:
        return json.loads(response.read())["message"]["content"]


def accept(answer: str, forbidden: set[str]) -> tuple[str | None, str]:
    """The answer's hint and "ok", or None and why it was rejected."""
    match = re.search(r"^##\s*Hint\s*$(.*)", answer, re.M | re.S)
    if not match:
        return None, "no Hint section"
    hint = match.group(1).strip()
    blocks = re.findall(r"```python\n(.*?)```", hint, re.S)
    if len(blocks) != 1:
        return None, f"{len(blocks)} python blocks"
    try:
        tree = ast.parse(blocks[0])
    except SyntaxError as exc:
        return None, f"example does not parse: {exc}"
    if not any(isinstance(node, ast.ClassDef) for node in tree.body):
        return None, "example defines no class"
    words = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", hint.lower()))
    named = sorted(w for w in forbidden if w.lower() in words)
    if named:
        return None, "names " + ", ".join(named)
    return hint, "ok"


HEADER = """\
# {what},
# with the design hint written by the editor's model from its own
# failures on plain programs (scripts/reflect_example.py, attempt {attempt};
# results/reflect/) in place of our worked example: 3 of every 4 samples get
# it, the rest the plain prompt. Pairs keep the plain prompt. Written by
# reflect_example.py; docs/progress_report.md, "A design the system finds
# itself".
"""


def write_configs(hint: str, attempt: int) -> None:
    """Write dev/train config variants that reuse the accepted design hint."""

    class Literal(str):
        """Mark YAML hint text for literal-block serialization."""

        pass

    yaml.add_representer(
        Literal, lambda dumper, s: dumper.represent_scalar("tag:yaml.org,2002:str", s, style="|")
    )
    hints = ["", Literal(hint), Literal(hint), Literal(hint)]
    configs = {
        "rtx5070_hist_dev_reflect": (
            "History suite, dev tasks, base writer: the dev gate",
            {
                "extends": "rtx5070_hist2_dev.yaml",
                "name": "rtx5070-hist-dev-reflect",
                "writer": {"samples_per_task": 8, "design_hints": hints},
            },
        ),
        "rtx5070_hist_train_reflect": (
            "History suite, train tasks: D's train collection (rtx5070_hist_train_hints2.yaml)",
            {
                "extends": "rtx5070_hist_train_hints2.yaml",
                "name": "rtx5070-hist-train-reflect",
                "writer": {"design_hints": hints},
            },
        ),
    }
    for name, (what, data) in configs.items():
        path = CONFIGS / f"{name}.yaml"
        body = yaml.dump(data, sort_keys=False, allow_unicode=True, width=1000)
        path.write_text(HEADER.format(what=what, attempt=attempt) + body)
        if load_config(path).writer.design_hints[1] != hint:
            raise SystemExit(f"{path}: the hint did not survive the round trip")


def main() -> None:
    """Generate, validate, and save an editor-proposed writer design hint."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--skip", type=int, default=0, help="use the (skip+1)-th accepted answer")
    parser.add_argument("--dry-run", action="store_true", help="build the prompt only")
    parser.add_argument("--log-dir", type=Path, default=Path("../results/reflect"))
    parser.add_argument("--hint-out", type=Path, default=Path("../results/reflect/hint.md"))
    parser.add_argument(
        "--gate",
        type=Path,
        help="only check the dev gate on this config: exit 0 if at least 15%% of the "
        "hinted samples pass the initial checks, 3 otherwise",
    )
    args = parser.parse_args()
    if args.gate:
        raise SystemExit(0 if gate(args.gate) >= GATE else 3)

    cases = [c for name in COLLECTIONS for c in first_change_cases(name)]
    chosen = pick(cases)
    prompt = PROMPT.format(cases=render(chosen))
    tasks = {c.task_id for c in cases}
    classes = set()
    for case in chosen:
        classes |= {
            node.name
            for node in ast.walk(ast.parse(case.program.replace("# file:", "#")))
            if isinstance(node, ast.ClassDef)
        }
    forbidden = tasks | classes | {"undo"}
    print(
        f"{len(cases)} first changes of plain programs on {len(tasks)} tasks "
        f"({sum(c.worked for c in cases)} worked); {len(chosen)} shown from "
        f"{len({c.task_id for c in chosen})} tasks "
        f"({sum(c.worked for c in chosen)} worked); prompt {len(prompt)} characters"
    )
    for c in chosen:
        print(f"  shown: {c.task_id} {c.sequence_id} ({c.collection}) worked={c.worked}")
    args.log_dir.mkdir(parents=True, exist_ok=True)
    (args.log_dir / "prompt.md").write_text(prompt)
    if args.dry_run:
        return

    accepted = []
    for attempt in range(MAX_ATTEMPTS):
        cache = args.log_dir / f"attempt_{attempt}.json"
        if cache.exists():
            answer = json.loads(cache.read_text())["answer"]
        else:
            answer = ask(prompt, seed=SHUFFLE_SEED + attempt)
            cache.write_text(json.dumps({"seed": SHUFFLE_SEED + attempt, "answer": answer}))
        hint, why = accept(answer, forbidden)
        print(f"attempt {attempt}: {why}")
        if hint is not None:
            accepted.append((attempt, hint))
            if len(accepted) > args.skip:
                break
    if len(accepted) <= args.skip:
        raise SystemExit(f"only {len(accepted)} accepted answers in {MAX_ATTEMPTS} attempts")
    attempt, hint = accepted[args.skip]
    args.hint_out.write_text(hint + "\n")
    write_configs(hint, attempt)
    print(f"hint from attempt {attempt} written to {args.hint_out} and the two configs")


if __name__ == "__main__":
    main()
