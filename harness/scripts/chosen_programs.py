"""Write an SFT training file from the chosen programs of a preference-pair file.

The "SFT on the editor's chosen programs" writer (docs/progress_report.md,
"SFT on the editor's chosen programs") imitates the program the editor
preferred in each pair and never sees the rejected one. By default it keeps
one row per pair, so a program chosen in three pairs appears three times:
exactly the programs and weights of the NLL term of a DPO+NLL writer trained
on the same pairs, without the preference term. With --unique each chosen
program appears once.

Each output row is {"task_id", "candidate_id", "prompt", "completion"}, the
format of scripts/sft_programs.py, which harness.train_sft reads. The pair's
prompt and its rendered chosen program are copied unchanged.

This reads one JSONL file and writes another; it runs no models or sandboxes.

Usage (from harness/):
    uv run python scripts/chosen_programs.py \
        --pairs runs/rtx5070_pc/dpo/hist2_dpo.jsonl \
        --out runs/rtx5070_pc/dpo/hist2_chosen_sft.jsonl
    # each chosen program once:
    uv run python scripts/chosen_programs.py --pairs PAIRS.jsonl --out OUT.jsonl --unique
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path

# Columns every pair needs; the rest of a pair (scores, sources, ...) is ignored.
REQUIRED = ("task_id", "prompt", "chosen", "chosen_id")


def chosen_rows(pairs: Iterable[dict], *, unique: bool = False) -> list[dict]:
    """Turn preference pairs into SFT rows of their chosen programs.

    Rows keep the order of the pairs. With unique=True a program (by its
    chosen_id) is kept only the first time it is chosen.
    """
    rows, seen = [], set()
    for number, pair in enumerate(pairs, start=1):
        missing = [key for key in REQUIRED if not isinstance(pair.get(key), str)]
        if missing:
            raise ValueError(f"pair {number}: missing or non-text {', '.join(missing)}")
        if unique and pair["chosen_id"] in seen:
            continue
        seen.add(pair["chosen_id"])
        rows.append(
            {
                "task_id": pair["task_id"],
                "candidate_id": pair["chosen_id"],
                "prompt": pair["prompt"],
                "completion": pair["chosen"],
            }
        )
    return rows


def read_pairs(path: Path) -> list[dict]:
    """Read a JSONL pairs file, skipping blank lines."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def main(argv: list[str] | None = None) -> None:
    """Write the chosen programs of --pairs to --out and print a one-line summary."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pairs", required=True, type=Path, help="preference pairs (JSONL)")
    parser.add_argument("--out", required=True, type=Path, help="SFT rows to write (JSONL)")
    parser.add_argument("--unique", action="store_true", help="keep each chosen program once")
    args = parser.parse_args(argv)
    rows = chosen_rows(read_pairs(args.pairs), unique=args.unique)
    if not rows:
        raise SystemExit(f"{args.pairs}: no pairs")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    programs = len({row["candidate_id"] for row in rows})
    tasks = len({row["task_id"] for row in rows})
    print(f"wrote {len(rows)} rows ({programs} programs) from {tasks} tasks -> {args.out}")


if __name__ == "__main__":
    main()
