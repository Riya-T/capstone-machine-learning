"""Unit tests for scripts/chosen_programs.py (SFT rows from chosen programs).

Usage:
    uv run pytest tests/scripts/test_chosen_programs.py
"""

import json

import chosen_programs as cp
import pytest


def pair(task="t", chosen_id="a", rejected_id="b", prompt="P"):
    """A minimal preference pair with extra columns the script must ignore."""
    return {
        "task_id": task,
        "prompt": prompt,
        "chosen": f"program {chosen_id}",
        "chosen_id": chosen_id,
        "rejected": f"program {rejected_id}",
        "rejected_id": rejected_id,
        "margin": "1",
    }


def test_one_row_per_pair_keeps_repeated_programs():
    rows = cp.chosen_rows([pair(chosen_id="a"), pair(chosen_id="a", rejected_id="c")])
    assert [row["candidate_id"] for row in rows] == ["a", "a"]


def test_unique_keeps_first_occurrence_only():
    pairs = [pair(chosen_id="a"), pair(chosen_id="b"), pair(chosen_id="a")]
    rows = cp.chosen_rows(pairs, unique=True)
    assert [row["candidate_id"] for row in rows] == ["a", "b"]


def test_row_copies_prompt_and_chosen_program_only():
    row = cp.chosen_rows([pair(task="aquarium", prompt="Write it")])[0]
    assert row == {
        "task_id": "aquarium",
        "candidate_id": "a",
        "prompt": "Write it",
        "completion": "program a",
    }


def test_rejected_program_never_appears():
    rows = cp.chosen_rows([pair(chosen_id="a", rejected_id="b")])
    assert "program b" not in json.dumps(rows)


@pytest.mark.parametrize("key", cp.REQUIRED)
def test_missing_column_names_the_pair(key):
    bad = pair()
    del bad[key]
    with pytest.raises(ValueError, match=f"pair 2: .*{key}"):
        cp.chosen_rows([pair(), bad])


def test_read_pairs_skips_blank_lines(tmp_path):
    path = tmp_path / "pairs.jsonl"
    path.write_text(json.dumps(pair()) + "\n\n" + json.dumps(pair(chosen_id="z")) + "\n")
    assert [p["chosen_id"] for p in cp.read_pairs(path)] == ["a", "z"]


def test_main_writes_rows_and_summary(tmp_path, capsys):
    pairs = tmp_path / "pairs.jsonl"
    pairs.write_text("".join(json.dumps(p) + "\n" for p in [pair(), pair(task="u")]))
    out = tmp_path / "sub" / "sft.jsonl"
    cp.main(["--pairs", str(pairs), "--out", str(out)])
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert len(rows) == 2
    assert "wrote 2 rows (1 programs) from 2 tasks" in capsys.readouterr().out


def test_main_rejects_an_empty_pairs_file(tmp_path):
    pairs = tmp_path / "pairs.jsonl"
    pairs.write_text("\n")
    with pytest.raises(SystemExit, match="no pairs"):
        cp.main(["--pairs", str(pairs), "--out", str(tmp_path / "out.jsonl")])
