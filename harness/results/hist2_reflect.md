# A design the pipeline finds itself

History suite, 2026-12-02 and 03. The plan and the four comparisons were
fixed in `docs/progress_report.md` before the run ("A design the system
finds itself"). Every earlier history-suite writer was trained on samples
drawn with a worked example that we wrote. Here the editor's own model
writes the example, and D's collection, pairs and recipe are repeated with
it.

**Answer.** The pipeline did not find a useful design by itself. When it
could not name undo, the editor's model wrote a rule that points the right
way ("roll back") and an example class that does not follow it. Samples
drawn with that hint contain no copy designs and edit no better, so the
pairs hold no design difference. Over three seeds the trained writer is
level with the original writer: +0.01 (−0.07 to +0.10) changes before the
first failure on programs that pass, and −0.36 (−0.54 to −0.20) below D.
Its programs are built like the original writer's, and the mechanism found
in `undo_mechanism.md` predicts its scores (post hoc).

## 1. The hint

`scripts/reflect_example.py` shows the frozen 14B model (temperature 0.7,
fixed seeds) plain-prompt programs of the train tasks. For each program it
sees the first change of one sequence, the editor's attempt as a diff when
it failed, and how many of the change's hidden tests passed. Tasks where
the same change worked for one plain program and failed for another come
first. The model is asked for a short design rule and a small complete
example class for a made-up specification, naming no task, class, change
or undo. The first answer whose example parses and that names none of
these is the hint. The prompt and every answer are in `reflect/`
(`prompt.md`, `attempt_0.json` to `attempt_3.json`).

- Attempts 0, 1 and 2 named undo and were rejected.
- Attempt 3 was accepted (`reflect/hint.md`). Its rule: "Write the class in
  a way that allows for a consistent state before and after any operation
  ... This will make it easier to implement transactional approaches where
  multiple operations can be attempted and rolled back if any part of the
  operation fails." Its example, an `Inventory` class, changes public
  dictionaries in place and keeps no copy and no record of operations.

## 2. Dev gate

The base writer drew 8 samples per dev task, 6 of them with the hint, up to
the initial checks. The rule: at least 15% of the hinted samples pass.
11 of 24 passed (46%), so the hint was used (`reflect/dev_gate.txt`). All
13 passing dev programs are in-place programs (`reflect/dev_gate_designs.md`).

## 3. Collection and pairs

D's train collection with the hint in place of ours: the same 16 train
tasks and sample seeds, the hint for 3 of every 4 samples, the 14B editor
with 5 turns, one trial per sequence. The plain quarter repeats D's plain
samples. Pairs by D's rule, plain prompt.

| | D (our example) | Found hint |
|---|---|---|
| Hinted samples passing the initial checks | 33 of 192 (17%) | 70 of 192 (36%) |
| Plain samples passing | 46 of 64 (72%) | 46 of 64 (72%) |
| Passing programs that are copy designs | 33 of 79 | 0 of 116 |
| Copy programs' edit score against the task's mean | +0.13 (+0.04 to +0.23) | – |
| Hinted programs' edit score against the task's mean | not computed | −0.03 to +0.00 per hinted slot |
| Pairs | 83 | 97 |

`reflect/train_designs.md`, `reflect/hint_summary.md`. The pairs are
`data/history-v1/hist2_dpo_reflect.jsonl`.

## 4. Training

D's recipe with nothing chosen again: DPO with an NLL term of weight 1,
learning rate 3e-5, 3 epochs (37 steps), seeds 42, 43 and 44, about 28
minutes each. Last-step reward accuracy 0.67, 1.00 and 0.67.

Dev samples of seed 42 (`reflect/dev_designs_hist2_rpo_d_reflect.md`): 21
of 64 pass the initial checks (base writer 30, D 20), all in-place
programs (D: 10 of 20 copy designs).

## 5. Eval

The 14B editor, the 4 eval tasks' files from before c066f99, as for D.
Paired task bootstrap over the tasks where both writers have passing
programs.

| Seed | Pass rate (base) | − original writer, programs that pass | − D same seed, programs that pass | Copy designs among passing programs |
|---|---|---|---|---|
| 42 | 47% (64%) | +0.03 (−0.08 to +0.13) | −0.22 (−0.36 to −0.05) | 0 of 65 (D: 29 of 60) |
| 43 | 47% (64%) | +0.07 (−0.06 to +0.21) | −0.36 (−0.62 to −0.10) | 0 of 68 |
| 44 | 45% (66%) | +0.00 (−0.06 to +0.08) | −0.48 (−0.73 to −0.25) | 0 of 56 |

The comparisons fixed before the run, over the three seeds
(`hist2_seed_pool.py`, `reflect/pooled.md`):

1. Found design − original writer, programs that pass (primary): **+0.01
   (−0.07 to +0.10)**, 8 tasks.
2. The same per writer sample: −0.00 (−0.05 to +0.05), 10 tasks.
3. Found design − D, same seeds, programs that pass: −0.36 (−0.54 to
   −0.20), 7 tasks; per writer sample −0.13 (−0.30 to +0.02).
4. Found design − prompted writer, per writer sample: +0.03 (−0.04 to
   +0.10); on programs that pass −0.54 (−0.77 to −0.30).

Per task and seed: `reflect/compare_*.md`; design classes:
`reflect/eval_designs_*.md`.

## 6. Why (post hoc)

`undo_mechanism.md` found that undo works when each public method does its
own work, and fails when a composite calls the class's other
state-changing methods; among the programs that don't, private state goes
with success. Over the 17 earlier eval writers, the share of trials on
programs that are both not nested and all private tracks the mean score
(correlation 0.86). The found-design writers' programs
(`scripts/reflect_mechanism.py`, `reflect/mechanism.md`):

| Writer | Trials | Nested | Not nested, all private | Not nested, some public | Undo works, when reached | Mean score |
|---|---:|---:|---:|---:|---:|---:|
| base | 142 | 56% | 0% | 44% | 0 of 114 | 0.30 |
| found, seed 42 | 110 | 58% | 7% | 35% | 4 of 90 | 0.40 |
| found, seed 43 | 108 | 48% | 4% | 48% | 4 of 91 | 0.43 |
| found, seed 44 | 102 | 63% | 4% | 33% | 0 of 89 | 0.37 |

They nest as often as the original writer and almost never write the flat,
private programs that take undo. The line fitted on the 17 earlier writers
(score = 0.33 + 0.64 × share) predicts 0.38, 0.36 and 0.36; they score
0.40, 0.43 and 0.37. With them the correlation over 20 writers is 0.87.

## Reproduce

From `harness/` inside WSL (`.venv/bin/python`; scripts from
`harness/scripts` with `PYTHONPATH=.`). The eval steps and
`reflect_mechanism.py` need the 4 eval tasks' files from before c066f99
(`git checkout c066f99^ -- harness/tasks/{coin_vaults,grain_silos,rehearsal_setlists,server_racks}`,
restored afterwards with `git checkout HEAD -- ...`).

```
python reflect_example.py --skip 0                     # the hint (scripts/)
python -m harness collect --config configs/rtx5070_hist_dev_reflect.yaml --until initial
python reflect_example.py --gate ../configs/rtx5070_hist_dev_reflect.yaml
python -m harness collect --config configs/rtx5070_hist_train_reflect.yaml
python -m harness report --config configs/rtx5070_hist2_train_reflect_aggregate.yaml --out <dir>
# D's recipe on <dir>/preferences.jsonl: --nll-weight 1 --learning-rate 3e-5 --epochs 3 --seed 42/43/44
python -m harness collect --config configs/rtx5070_hist2_eval_hist2_rpo_d_reflect.yaml   # _s43, _s44
python eval_compare.py --base ../configs/rtx5070_hist2_eval.yaml --other ../configs/rtx5070_hist2_eval_hist2_rpo_d_reflect.yaml
python hist2_seed_pool.py --group base=base --group found=_hist2_rpo_d_reflect,_hist2_rpo_d_reflect_s43,_hist2_rpo_d_reflect_s44
python reflect_mechanism.py
```
