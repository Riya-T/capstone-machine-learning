# Fresh-collection replication of setting D

D's three training seeds (`hist2_eval.md`) were all trained on the 83 pairs
of one train collection. Only the training seed changed, never the
programs or the editor's trials on them. Noah's run on the Nexus cluster
trained D's recipe on a fresh collection of the same config and gained
+0.05 (−0.06 to +0.18) over the base writer (`partial_credit.md`), on other
hardware and in another sandbox. This page repeats that test on the PC: two
fresh draws of D's train collection, D's recipe on each, and the same eval.
The plan and the comparisons were fixed before the run
(`docs/progress_report.md`, "Fresh-collection replication", 2026-11-30).

## What was run

- **Collections.** Two new draws of `rtx5070_hist_train_hints2.yaml`, the
  collection D was trained on: same writer, prompt, worked example, 16
  train tasks, 5 editor turns and one trial per sequence. Only the samples
  are new: f16 draws samples 16 to 31 (`rtx5070_hist_train_hints2_f16.yaml`),
  f32 samples 32 to 47 (`_f32.yaml`), each with that sample's own seed and
  design hint (`writer.first_sample`). None of the fresh programs is in the
  original draw, so every editing trial is new.
- **Pairs.** D's rule: every pair of a task's programs with unequal mean
  editing scores (`rtx5070_hist2_train_f16_aggregate.yaml`, `_f32`).
- **Training.** D's recipe with nothing chosen again: DPO+NLL, NLL weight
  1, lr 3e-5, 3 epochs, beta 0.1, seed 42, max length 3200. Writers
  `hist2_rpo_d_f16` and `hist2_rpo_d_f32`.
- **Eval.** As for D: the 14B editor, the 10 eval tasks with the files from
  before c066f99, 2 sequences of 3 changes, 5 turns, 1 trial per sequence,
  up to 8 passing programs per task.

| Collection | Run | Passing programs | Copy designs among them | Pairs |
|---|---|---:|---:|---:|
| Original (D) | – | 74 | 45% | 83 |
| f16 | 20261130T184304Z-d30ccc | 73 | 52% | 109 |
| f32 | 20261201T042214Z-b0c8df | 85 | 59% | 127 |

In all three collections the copy programs score above their task's mean
and the in-place programs below it (original +0.13 and −0.10, f16 +0.18 and
−0.19, f32 +0.14 and −0.19), so the fresh pairs favour the copy design at
least as strongly as D's did.

Eval runs: 20261201T002200Z-fa71d6 (f16, 158 editing steps) and
20261201T104059Z-e14faf (f32, 171 steps), both without infrastructure
errors.

## Results

Changes done before the first failure on programs that pass, paired task
bootstrap (20000 resamples, seed 20261105):

| Comparison (fixed before the run) | Tasks | Difference | 95% interval |
|---|---:|---:|---|
| 1. f16 − base | 10 | +0.12 | +0.04 to +0.22 |
| 1. f32 − base | 9 | +0.16 | +0.06 to +0.28 |
| 2. f16 − D seed 42 | 9 | −0.13 | −0.26 to −0.02 |
| 2. f32 − D seed 42 | 8 | −0.15 | −0.27 to −0.04 |
| 3. Fresh (2 draws) − base | 9 | +0.15 | +0.06 to +0.25 |
| 3. Fresh (2 draws) − D (3 seeds) | 7 | −0.25 | −0.40 to −0.12 |

For comparison, D over its three seeds gains +0.34 (+0.17 to +0.53) over
the base writer on 8 tasks.

Reported alongside:

| Writer | Samples passing (10 tasks) | Copy designs among them | Per sample − base |
|---|---:|---:|---|
| Base | 58% | 0% | – |
| D seed 42 | 38% | 48% | +0.05 (−0.04 to +0.15) |
| D, 3 seeds | 38% to 48% | | +0.13 (−0.00 to +0.28) |
| f16 | 42% | 24% | +0.01 (−0.10 to +0.13) |
| f32 | 39% | 33% | +0.03 (−0.05 to +0.13) |
| Fresh, 2 draws | | | +0.02 (−0.07 to +0.13) |

Per sample, a sample that fails the initial checks counts 0. On the 4 dev
tasks (reported, not a gate), 17 (f16) and 23 (f32) of 64 samples pass
(base 30, D seed 42 20), with 24% and 26% copy designs (D seed 42 50%).

Against the prompted writer (computed after the results): −0.40 (−0.63 to
−0.17) on programs that pass and +0.06 (−0.05 to +0.19) per sample over
the two draws.

## Where the difference from D comes from (computed after the results)

`scripts/hist2_design_within.py` splits each writer's programs by design
and compares like with like within tasks:

| Comparison | D seeds 42, 43, 44 | f16 | f32 |
|---|---|---|---|
| In-place programs − base writer's (all in place) | +0.47, +0.60, +0.55 | +0.10 (−0.00 to +0.21) | +0.19 (+0.06 to +0.32) |
| Copy programs − prompted writer's copy programs | −0.49, −0.15, −0.26 | −0.56 (−0.90 to −0.23) | −0.57 (−0.83 to −0.30) |

D's gain over the base writer came mostly from in-place programs that the
editor finds much easier to change than the base writer's (finding 29 in
the progress report). The fresh writers' in-place programs are only a
little better than the base writer's, and their copy programs are as far
below the prompted writer's as D seed 42's. They also write fewer copy
programs than D, although their pairs favoured that design more.

## What this says

- **The gain over the base writer replicates.** Both fresh collections, by
  the rule fixed beforehand, give a writer whose passing programs the
  editor gets further with (+0.12 and +0.16). So the history-suite gain is
  not one collection's luck.
- **But its size depends on the collection.** Both fresh writers fall below
  D seed 42, the same recipe on the original collection, and over seeds
  and draws the fresh writers trail D by 0.25 (0.12 to 0.40). The fresh
  gain is about half of D's. What made D's in-place programs so much easier
  to change is in that collection's pairs, not in the recipe.
- **Per writer sample, the fresh writers gain nothing.** They pass the
  initial checks less often than the base writer (39% and 42% against
  58%), and that cancels their gain on programs that pass. D was borderline
  per sample (+0.13, −0.00 to +0.28).
- **Noah's cluster result fits this picture.** His +0.05 (−0.06 to +0.18)
  is below both PC draws but within the spread a collection can give. The
  PC draws, with matched hardware and sandbox, are the more direct test.

## Limits

- Two fresh collections and one training seed each: the seed spread of D
  (+0.24 to +0.45 against base) is as large as the gap between D and the
  fresh writers, so the comparison with D rests on pooling.
- D's recipe was chosen on the dev tasks with the original collection's
  pairs, so some of D's lead may be selection on that collection. The fresh
  writers had no such choice, so their gain is the cleaner estimate of what
  the recipe gives.
- One editor (the 14B editor). With Phi-4 only the original writers were
  edited (`hist2_second_editor.md`).

## Reproduce

From `harness/`, inside WSL (the eval needs the 4 eval tasks' files from
before c066f99, as in `hist2_eval.md`):

```bash
for f in f16 f32; do
  .venv/bin/python -m harness collect --config configs/rtx5070_hist_train_hints2_$f.yaml
  .venv/bin/python -m harness report --config configs/rtx5070_hist2_train_${f}_aggregate.yaml \
    --out runs/rtx5070_pc/dpo/hist2_train_$f
  cp runs/rtx5070_pc/dpo/hist2_train_$f/preferences.jsonl runs/rtx5070_pc/dpo/hist2_dpo_$f.jsonl
  .venv/bin/python -m harness.train_dpo runs/rtx5070_pc/dpo/hist2_dpo_$f.jsonl \
    --model <Qwen2.5-Coder-7B-Instruct> --output-dir <adapters>/hist2_rpo_d_$f \
    --max-length 3200 --nll-weight 1 --learning-rate 3e-5 --epochs 3
  # serve as writer-hist2_rpo_d_$f-ctx8k (README, "Serving the trained writer"), then
  .venv/bin/python -m harness collect --config configs/rtx5070_hist2_dev_hist2_rpo_d_$f.yaml --until initial
  .venv/bin/python -m harness collect --config configs/rtx5070_hist2_eval_hist2_rpo_d_$f.yaml
done
cd scripts
PYTHONPATH=. ../.venv/bin/python eval_compare.py --base ../configs/rtx5070_hist2_eval.yaml \
  --other ../configs/rtx5070_hist2_eval_hist2_rpo_d_f16.yaml   # and _f32, and --base ..._hist2_rpo_d.yaml
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group base=base \
  --group fresh=_hist2_rpo_d_f16,_hist2_rpo_d_f32
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py \
  --group d=_hist2_rpo_d,_hist2_rpo_d_s43,_hist2_rpo_d_s44 \
  --group fresh=_hist2_rpo_d_f16,_hist2_rpo_d_f32
PYTHONPATH=. ../.venv/bin/python design_classes.py --writer d_train=../configs/rtx5070_hist_train_hints2.yaml \
  --writer f16=../configs/rtx5070_hist_train_hints2_f16.yaml
PYTHONPATH=. ../.venv/bin/python hist2_design_within.py
```
