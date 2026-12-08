"""Counterfactual preference pairs on the history suite's train tasks.

The base writer's own passing programs, drawn without our worked example,
are each rewritten by two standard refactorings that keep the behaviour
(Fowler's Inline Method, for a public method's calls to the class's other
state-changing methods, and Encapsulate Field, a leading underscore on every
state attribute). The editor edits both versions on every sequence with the
same seed, and the version that gets further is chosen; ties give no pair.
So the two programs of a pair differ in one structural respect, and the
editor, not we, decides which way the preference goes. A second file pairs
the same programs by the rule alone (the rewritten version always chosen),
for the ablation. docs/progress_report.md, "Counterfactual pairs" (planned
before the run).

Subcommands (all paths relative to harness/scripts):

- `prepare`: the passing programs of the POOL configs' writers, at most
  --cap per task in a fixed random order (seed SEED), each with its
  rewritten version (rewrite), which must pass the task's initial checks.
  Writes both versions under ../results/counterfactual/<task>/
  <candidate[:12]>/{original,rewritten}/ and manifest.json (round robin
  over tasks). Reads the collection stores; needs the Docker sandbox.
- `run`: the editor of EDIT_CONFIG edits both versions of each manifest
  program on every sequence with the same seed, appending to trials.jsonl;
  model answers are cached in --store. Resumable; stops after --hours.
- `pairs`: from the trials, ../runs/rtx5070_pc/dpo/<--name>.jsonl (the
  version the editor got further with; ties give no pair) and
  <--name>_rule.jsonl (the rewritten version always chosen).
- `report`: per refactoring, mean scores and wins of each version; the
  rewritten - original difference with a task bootstrap and a sign test;
  undo success per version; the difference per task.

Usage (from harness/scripts, inside WSL):
    PYTHONPATH=. ../.venv/bin/python counterfactual_pairs.py prepare --cap 6
    PYTHONPATH=. ../.venv/bin/python counterfactual_pairs.py run --hours 10 \
        --store /home/pc/counterfactual/store
    PYTHONPATH=. ../.venv/bin/python counterfactual_pairs.py pairs --name hist2_cf
    PYTHONPATH=. ../.venv/bin/python counterfactual_pairs.py report
"""

import argparse
import hashlib
import json
import logging
import random
import time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from design_classes import classify, source
from design_probe import run_trial
from diagnostics import load_records
from nesting_probe import inline_variant, mean, nested, private_state, private_variant, sign_test

from harness.config import load_config
from harness.models.parser import render_program

# Train collections of the base writer; per config the design hints whose
# samples count (None: every sample). Our worked example is left out.
POOL = {
    "../configs/rtx5070_hist_train_hints2.yaml": {""},
    "../configs/rtx5070_hist_train_hints2_f16.yaml": {""},
    "../configs/rtx5070_hist_train_hints2_f32.yaml": {""},
    "../configs/rtx5070_hist_train_reflect.yaml": None,
}
EDIT_CONFIG = "../configs/rtx5070_hist_train_hints2.yaml"  # D's train editor
OUT = Path("../results/counterfactual")  # versions, manifest and trials
PAIRS = Path("../runs/rtx5070_pc/dpo")  # where the pair files go
ARMS = ("original", "rewritten")
SEED = 20261206  # program order in prepare, and the bootstrap
CAP = 6  # default programs per task


def rewrite(code: str):
    """(rewritten text, refactorings applied) or None if neither applies.

    Inline Method first ("inline", required for a nested program), then
    Encapsulate Field ("private", when some state attribute is public)."""
    text, done = code, []
    if nested(text):
        made = inline_variant(text)
        if made is None:
            return None  # a nested program that cannot be inlined is left out
        text = made[1]
        done.append("inline")
    if private_state(text) is False:
        made = private_variant(text)
        if made is not None:
            text = made[1]
            done.append("private")
    return (text, done) if done else None


def features(code: str) -> dict:
    """The design features of a program kept in the manifest: nested (bool),
    private (all state private: True/False, None without state) and copy (its
    design_classes class: log, snapshot or plain)."""
    return {"nested": bool(nested(code)), "private": private_state(code), "copy": classify(code)}


def prepare(args) -> None:
    """Draw at most args.cap passing programs per task from the POOL
    collections, rewrite each, and keep those whose rewritten version passes
    the task's initial checks: both versions written under OUT, the
    manifest to OUT/manifest.json. Prints the pool, the kept programs per
    task and why the rest were left out. Needs the sandbox image (Docker)."""
    from harness.registry import load_tasks
    from harness.sandbox.evaluator import Evaluator
    from harness.sandbox.runner import make_runner

    cfg = load_config(Path(EDIT_CONFIG))
    tasks = load_tasks(cfg.tasks)
    # task -> (candidate id, config path, program); each program once over all configs
    pool, seen = defaultdict(list), set()
    for path, allowed in POOL.items():
        pcfg = load_config(Path(path))
        hints = pcfg.writer.design_hints or ("",)
        records, programs = load_records(pcfg)
        for record in records:
            for c in record.candidates:
                if not c.initially_passed or c.candidate_id in seen:
                    continue
                # a sample's hint is hints[sample index % number of hints]; keep the
                # program if some sample of it was sent an allowed hint
                if allowed is not None and not any(
                    hints[i % len(hints)] in allowed for i in c.sample_indices
                ):
                    continue
                seen.add(c.candidate_id)
                pool[record.task_id].append((c.candidate_id, path, programs[c.candidate_id]))
    runner = make_runner(cfg, owner="counterfactual")
    runner.ensure_image()
    evaluator = Evaluator(runner, workers=cfg.execution.sandbox_workers)
    rng = random.Random(SEED)
    kept, skipped = {}, Counter()
    for task_id in sorted(pool):
        # sort first so the shuffle depends only on the seed, not on load order
        order = sorted(pool[task_id], key=lambda p: p[0])
        rng.shuffle(order)
        kept[task_id] = []
        for cid, path, blob in order:
            if len(kept[task_id]) >= args.cap:
                break
            name = next(iter(blob))
            code = source(blob)
            made = rewrite(code)
            if made is None:
                skipped["no refactoring applies"] += 1
                continue
            text, done = made
            if not evaluator.check_initial({name: text.encode()}, tasks[task_id]).passed:
                skipped["rewritten version fails the initial checks"] += 1
                continue
            for arm, body in zip(ARMS, (code, text), strict=True):
                f = OUT / task_id / cid[:12] / arm / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(body, encoding="utf-8")
            kept[task_id].append(
                {
                    "task": task_id,
                    "candidate": cid,
                    "config": Path(path).name,
                    "file": name,
                    "refactorings": done,
                    "original": features(code),
                    "rewritten": features(text),
                }
            )
    # round robin over tasks, so a run stopped early stays balanced
    manifest = [kept[t][k] for k in range(args.cap) for t in sorted(kept) if len(kept[t]) > k]
    OUT.mkdir(parents=True, exist_ok=True)
    data = {"arms": list(ARMS), "seed": SEED, "cap": args.cap, "programs": manifest}
    (OUT / "manifest.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(f"pool: {sum(len(v) for v in pool.values())} passing programs on {len(pool)} tasks")
    print(f"kept: {len(manifest)}; per task { ({t: len(v) for t, v in kept.items()}) }")
    print(f"left out: {dict(skipped)}")
    print("refactorings:", dict(Counter("+".join(m["refactorings"]) for m in manifest)))


def leading(steps) -> int:
    """A trial's score: the number of steps with status "success" before the
    first step without it."""
    n = 0
    for s in steps:
        if s.get("status") != "success":
            break
        n += 1
    return n


def run(args) -> None:
    """Edit both versions of every manifest program on each sequence with the
    same seed, appending one row per trial (task, candidate, arm, sequence,
    steps, score) to OUT/trials.jsonl. Trials already there are skipped;
    stops starting programs after args.hours hours. Needs the sandbox and
    the editor model; answers are cached in the store at args.store."""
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
    manifest = json.loads((OUT / "manifest.json").read_text())["programs"]
    results = OUT / "trials.jsonl"
    done = set()
    if results.exists():
        for line in results.read_text().splitlines():
            r = json.loads(line)
            done.add((r["candidate"], r["arm"], r["sequence"]))
    deadline = time.time() + args.hours * 3600
    with Store(Path(args.store)) as store, results.open("a", encoding="utf-8") as out:
        for m in manifest:
            if time.time() > deadline:
                print("time budget reached", flush=True)
                break
            task = tasks[m["task"]]
            sequences = task.sequences[: cfg.tasks.max_sequences or None]
            for arm in ARMS:
                path = OUT / m["task"] / m["candidate"][:12] / arm / m["file"]
                program = {m["file"]: path.read_bytes()}
                for seq in sequences:
                    if (m["candidate"], arm, seq.id) in done:
                        continue
                    seed = derive_seed(
                        cfg.seed, task.id, m["candidate"], seq.id, 0, "counterfactual"
                    )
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


def load_scores():
    """(manifest programs, scores: (candidate, arm) -> sequence -> score,
    steps: (candidate, arm, sequence) -> step rows), from OUT/manifest.json
    and OUT/trials.jsonl."""
    data = json.loads((OUT / "manifest.json").read_text())
    rows = [json.loads(line) for line in (OUT / "trials.jsonl").read_text().splitlines()]
    scores = defaultdict(dict)  # (candidate, arm) -> sequence -> score
    steps = {}
    for r in rows:
        scores[(r["candidate"], r["arm"])][r["sequence"]] = r["score"]
        steps[(r["candidate"], r["arm"], r["sequence"])] = r["steps"]
    return data["programs"], scores, steps


def complete(programs, scores):
    """Programs with both versions edited on the same, full set of sequences
    (at least two)."""
    out = []
    for m in programs:
        o, r = scores.get((m["candidate"], "original")), scores.get((m["candidate"], "rewritten"))
        if o and r and set(o) == set(r) and len(o) >= 2:
            out.append(m)
    return out


def pair_row(base: dict, chosen: dict, rejected: dict, rule: str) -> dict:
    """One preference pair: the fields of base plus each side's text, id and
    per-sequence scores, the rule that chose, and the margin (difference of
    the sides' mean scores, a Fraction written as a string such as "1/2").
    chosen and rejected are dicts with keys text, id, scores and mean."""
    return base | {
        "chosen": chosen["text"],
        "rejected": rejected["text"],
        "chosen_id": chosen["id"],
        "rejected_id": rejected["id"],
        "rule": rule,
        "chosen_scores": chosen["scores"],
        "rejected_scores": rejected["scores"],
        "margin": str(chosen["mean"] - rejected["mean"]),
    }


def pairs(args) -> None:
    """Write the pair files PAIRS/<args.name>.jsonl (the editor's choice per
    program, ties dropped) and PAIRS/<args.name>_rule.jsonl (the rewritten
    version always chosen), from the complete programs' trials."""
    from harness.registry import build_writer_prompt, load_tasks, load_template

    cfg = load_config(Path(EDIT_CONFIG))
    tasks = load_tasks(cfg.tasks)
    template = load_template(cfg.writer.prompt_template)
    programs, scores, _ = load_scores()
    labelled = complete(programs, scores)
    originals = {m["candidate"] for m in labelled}
    cf, rule, ties = [], [], 0
    for m in labelled:
        seqs = sorted(scores[(m["candidate"], "original")])
        text = {}
        for arm in ARMS:
            body = (OUT / m["task"] / m["candidate"][:12] / arm / m["file"]).read_bytes()
            text[arm] = render_program({m["file"]: body})
        ids = {
            "original": m["candidate"],
            "rewritten": hashlib.sha256(text["rewritten"].encode()).hexdigest(),
        }
        # scores per sequence, one rep each ([[s1], [s2], ...]), as in collection pairs
        per = {arm: [[scores[(m["candidate"], arm)][s]] for s in seqs] for arm in ARMS}
        means = {arm: Fraction(sum(x[0] for x in per[arm]), len(seqs)) for arm in ARMS}
        task = tasks[m["task"]]
        base = {
            "task_id": m["task"],
            "prompt": build_writer_prompt(task.writer_view(), template),
            "pairing_mode": "counterfactual",
            "strict_subset": False,
            "refactorings": m["refactorings"],
        }
        sides = {
            arm: {"text": text[arm], "id": ids[arm], "scores": per[arm], "mean": means[arm]}
            for arm in ARMS
        }
        rule.append(pair_row(base, sides["rewritten"], sides["original"], "rewrite"))
        if means["rewritten"] > means["original"]:
            cf.append(pair_row(base, sides["rewritten"], sides["original"], "counterfactual"))
        elif means["original"] > means["rewritten"]:
            cf.append(pair_row(base, sides["original"], sides["rewritten"], "counterfactual"))
        else:
            ties += 1
    for name, rows in ((args.name, cf), (args.name + "_rule", rule)):
        path = PAIRS / f"{name}.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        print(f"{path}: {len(rows)} pairs")
    toward = sum(r["rejected_id"] in originals for r in cf)  # the rewritten version chosen
    print(
        f"{len(labelled)} programs labelled; ties {ties}; counterfactual pairs {len(cf)}, "
        f"{toward} choosing the rewritten version"
    )


def report(_args) -> None:
    """Print the counterfactual results on the complete programs: a table
    per refactoring (programs, mean score of each version, programs better
    under each and ties), the rewritten - original difference with a task
    bootstrap and an exact sign test, undo success per version, and the
    mean difference per task."""
    programs, scores, steps = load_scores()
    labelled = complete(programs, scores)
    print(f"Programs with both versions edited on every sequence: {len(labelled)}")
    if not labelled:
        return
    print()
    print(
        "| Programs | Refactorings | Original | Rewritten "
        "| Rewritten better | Original better | Tie |"
    )
    print("|---|---|---:|---:|---:|---:|---:|")
    groups = [("all", labelled)] + [
        (k, [m for m in labelled if "+".join(m["refactorings"]) == k])
        for k in sorted({"+".join(m["refactorings"]) for m in labelled})
    ]
    for label, ms in groups:
        o = [mean(list(scores[(m["candidate"], "original")].values())) for m in ms]
        r = [mean(list(scores[(m["candidate"], "rewritten")].values())) for m in ms]
        b = sum(y > x for x, y in zip(o, r, strict=True))
        c = sum(x > y for x, y in zip(o, r, strict=True))
        print(
            f"| {len(ms)} | {label} | {mean(o):.2f} | {mean(r):.2f} | {b} | {c} | "
            f"{len(ms) - b - c} |"
        )
    o = {
        m["candidate"]: mean(list(scores[(m["candidate"], "original")].values())) for m in labelled
    }
    r = {
        m["candidate"]: mean(list(scores[(m["candidate"], "rewritten")].values())) for m in labelled
    }
    b = sum(r[c] > o[c] for c in o)
    c = sum(o[k] > r[k] for k in o)
    by_task = defaultdict(list)
    for m in labelled:
        by_task[m["task"]].append(r[m["candidate"]] - o[m["candidate"]])
    rng = random.Random(SEED)
    ts = list(by_task.values())
    boots = sorted(
        mean([x for t in (ts[rng.randrange(len(ts))] for _ in ts) for x in t]) for _ in range(20000)
    )
    print()
    print(
        f"Rewritten - original, changes before the first failure per sequence: "
        f"{mean([x for t in ts for x in t]):+.2f} (95% over {len(ts)} tasks "
        f"{boots[500]:+.2f} to {boots[19499]:+.2f}); {b} programs better rewritten, "
        f"{c} better original; exact sign test p = {sign_test(b, c):.4f}"
    )
    undo = defaultdict(list)
    for (cid, arm, _seq), st in steps.items():
        if cid not in o:
            continue
        for s in st:
            if s.get("kind") == "undo":
                undo[arm].append(s["status"] == "success")
    for arm in ARMS:
        print(f"Undo works when reached, {arm}: {sum(undo[arm])} of {len(undo[arm])}")
    print(
        "Per task (rewritten - original):",
        {t: f"{mean(v):+.2f} ({len(v)})" for t, v in sorted(by_task.items())},
    )


def main() -> None:
    """Parse the command line and run the chosen subcommand."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--cap", type=int, default=CAP)
    p = sub.add_parser("run")
    p.add_argument("--hours", type=float, default=10.0)
    p.add_argument("--store", default="/home/pc/counterfactual/store")
    p = sub.add_parser("pairs")
    p.add_argument("--name", default="hist2_cf")
    sub.add_parser("report")
    args = parser.parse_args()
    {"prepare": prepare, "run": run, "pairs": pairs, "report": report}[args.cmd](args)


if __name__ == "__main__":
    main()
