"""Write correctness pairs: a passing writer program over a failing one of the same task.

The writers trained on editing pairs pass the initial checks less often than
the base writer (results/hist2_fresh.md). These pairs are meant to be added
to the editing pairs so that training also keeps the writer's programs
correct. For each train task of the given collection that has editing pairs
in --tasks-from, this takes the writer's samples in sample order: the
programs that pass the initial checks (the first tasks.max_programs of them,
the programs the editor worked on, as in `sft_programs.py`) and the parsed
programs that fail them. The first --per-task failing programs are each paired
with a passing program, taken in turn. Samples without a parsed program or
without a recorded initial check are skipped (the count of the latter is
printed). Prompts are the plain writer prompt, as in the editing pairs.

This reads the existing collection store only; it runs no models or sandboxes.

Usage (from harness/):
    uv run python scripts/correctness_pairs.py --config configs/rtx5070_hist_train_hints2.yaml \
        --tasks-from runs/rtx5070_pc/dpo/hist2_dpo.jsonl --out runs/rtx5070_pc/dpo/hist2_corr.jsonl
"""

import argparse
import json
from pathlib import Path

from harness.collection.collect import Keys, sandbox_owner
from harness.config import load_config
from harness.models.parser import render_program
from harness.registry import build_writer_prompt, load_tasks, load_template, prompt_version
from harness.sandbox.runner import make_runner
from harness.store import Store


def pair_rows(task_id, prompt, passing, failing, per_task, render, config_name):
    """Pair each selected failing candidate with passing candidates cyclically."""
    if not passing:
        return []
    rows = []
    for i, rejected in enumerate(failing[:per_task]):
        chosen = passing[i % len(passing)]
        rows.append(
            {
                "task_id": task_id,
                "prompt": prompt,
                "chosen": render(chosen),
                "rejected": render(rejected),
                "chosen_id": chosen,
                "rejected_id": rejected,
                "rule": "correctness",
                "source": {"config": config_name},
            }
        )
    return rows


def main() -> None:
    """Write pairs of initially passing and failing writer programs."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--tasks-from", required=True, type=Path, help="editing pairs JSONL")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--per-task", type=int, default=4, help="failing programs per task")
    args = parser.parse_args()
    cfg = load_config(args.config)
    image_id = make_runner(cfg, owner=sandbox_owner(cfg)).existing_image_id()
    if image_id is None:
        raise SystemExit("sandbox image not found; initial checks are keyed by its id")
    keys = Keys.of(cfg, image_id)
    template = load_template(cfg.writer.prompt_template)
    lines = args.tasks_from.read_text(encoding="utf-8").splitlines()
    wanted = {json.loads(line)["task_id"] for line in lines}
    tasks = {t: task for t, task in load_tasks(cfg.tasks).items() if t in wanted}

    rows, unchecked = [], 0
    with Store(cfg.runs_dir) as store:
        for task in tasks.values():
            prompt = build_writer_prompt(task.writer_view(), template)
            seen, passing, failing = set(), [], []
            for sample in store.candidates(
                task.id, prompt_version(prompt), keys.writer, limit=cfg.writer.samples_per_task
            ):
                candidate_id = sample.candidate_id
                if candidate_id is None or candidate_id in seen:
                    continue
                seen.add(candidate_id)
                check = store.get_initial_check(
                    task.id, task.task_version, candidate_id, keys.sandbox
                )
                if check is None:
                    unchecked += 1
                    continue
                if check.passed:
                    if len(passing) < cfg.tasks.max_programs:
                        passing.append(candidate_id)
                else:
                    failing.append(candidate_id)
            if not passing:
                continue
            for row in pair_rows(
                task.id,
                prompt,
                passing,
                failing,
                args.per_task,
                lambda cid: render_program(store.get_blob(cid)),
                cfg.name,
            ):
                rows.append(row)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    print(
        f"wrote {len(rows)} pairs from {len({r['task_id'] for r in rows})} tasks -> {args.out}; "
        f"{unchecked} samples without an initial check skipped"
    )


if __name__ == "__main__":
    main()
