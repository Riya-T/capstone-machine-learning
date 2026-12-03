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
A second run then trained D's recipe on the pairs of all three collections
together, with three seeds ("Three collections together" below).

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
| Original (D) | – | 84 | 45% | 83 |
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

## Three collections together

D's recipe, with nothing chosen again, on the pairs of all three
collections: the 83 pairs of the original draw, the 109 of f16 and the 127
of f32, each built within its own collection (319 pairs,
`runs/rtx5070_pc/dpo/hist2_dpo_all3.jsonl`). Seeds 42, 43 and 44 give the
writers `hist2_rpo_d_all3`, `_all3_s43` and `_all3_s44`. The plan and the
comparisons were fixed before the run (`docs/progress_report.md`, "Three
collections together", 2026-12-01). The run took 06:37 to 23:21 on 12-01:
1.7 hours of training per seed, then the export and the eval. Eval runs
20261201T165959Z-eec52a, 20261201T230619Z-10ee1d and
20261202T041914Z-922ef8 have 160, 134 and 122 editing steps, none with
infrastructure errors.

| Comparison (fixed before the run) | Tasks | Difference | 95% interval |
|---|---:|---:|---|
| 1. All three (3 seeds) − base (primary) | 8 | +0.17 | +0.12 to +0.22 |
| 2. All three (3 seeds) − D (3 seeds) | 7 | −0.19 | −0.39 to −0.01 |
| 3. All three (3 seeds) − fresh (2 draws) | 7 | +0.03 | −0.03 to +0.12 |
| 4. All three (3 seeds) − prompted | 8 | −0.35 | −0.58 to −0.12 |

Reported alongside:

| Writer | − base | − D, same seed | Samples passing (10 tasks) | Copy designs among them |
|---|---|---|---:|---:|
| Seed 42 | +0.17 (+0.07 to +0.28) | −0.11 (−0.24 to +0.01) | 42% | 24% |
| Seed 43 | +0.19 (+0.09 to +0.31) | −0.23 (−0.43 to −0.06) | 32% | 27% |
| Seed 44 | +0.18 (+0.06 to +0.30) | −0.22 (−0.46 to +0.02) | 36% | 21% |

The base writer's samples pass 58% of the time. Per writer sample, a
sample that fails the initial checks counting 0, the three seeds gain
+0.02 (−0.09 to +0.13) over the base writer and +0.05 (−0.06 to +0.18) over
the prompted writer. They trail D by 0.11 (−0.24 to +0.01). On the 4 dev
tasks (reported, not a gate) 18 of seed 42's 64 samples pass (base 30, D
seed 42 20), 17% of them copy designs.

Split by design (computed after the results, `hist2_design_within.py`):

| Comparison | Seed 42 | Seed 43 | Seed 44 |
|---|---|---|---|
| In-place programs − base writer's | +0.25 (+0.09 to +0.43) | +0.27 (+0.11 to +0.46) | +0.13 (+0.01 to +0.27) |
| Copy programs − prompted writer's copy programs | −0.57 (3 tasks) | −0.52 (−0.79 to −0.29) | +0.15 (4 tasks) |

What this says:

- **The gain over the base writer is real and steady.** All three seeds
  gain +0.17 to +0.19, and the pooled interval is narrow (+0.12 to +0.22).
  D's three seeds ranged from +0.24 to +0.45.
- **More pairs from more collections do not make it larger.** Almost four
  times D's pairs give the same gain as one fresh collection (+0.03, −0.03 to
  +0.12), and less than D. D's larger gain belongs to its collection, and
  perhaps to the recipe having been chosen on it. It does not come from
  the recipe or the number of pairs.
- **The writers move away from copying.** Although the pairs favour the
  copy design, only 21% to 27% of these writers' passing programs copy
  (D seed 42 48%). Their in-place programs are easier to change than the
  base writer's (+0.13 to +0.27), which is where the gain comes from, as
  for D.
- **Per sample, there is still no gain.** These writers pass the initial
  checks 32% to 42% of the time against 58%. That cancels their gain on
  programs that pass, as it did for the fresh writers.

## Correctness pairs added

The same 319 editing pairs plus 120 correctness pairs from the same three
train collections (`scripts/correctness_pairs.py`): for each task with
editing pairs, the first 4 samples that fail the initial checks, each
paired with a passing program of the task. That makes 439 pairs
(`runs/rtx5070_pc/dpo/hist2_dpo_all3c.jsonl`). 98 of the 120 failing
programs are copy designs, so these pairs also lean against copying. D's
recipe, seeds 42, 43 and 44: `hist2_rpo_d_all3c`, `_all3c_s43`,
`_all3c_s44`. The plan and comparisons were fixed before the run
(`docs/progress_report.md`, "Correctness pairs added", 2026-12-02). Each
seed trained for 2.3 hours. Eval runs 20261202T103347Z-b11b01,
20261202T182903Z-4198ad (seed 43, resumed after a failed export) and
20261202T235632Z-89ca0a have 182, 105 and 167 editing steps, with no
infrastructure errors.

| Comparison (fixed before the run) | Tasks | Difference | 95% interval |
|---|---:|---:|---|
| 1. With correctness pairs (3 seeds) − base, per writer sample (primary) | 10 | +0.00 | −0.08 to +0.08 |
| 2. The same on programs that pass | 6 | +0.06 | +0.01 to +0.11 |
| 3a. With − without (three-collection writers), per sample | 10 | −0.01 | −0.12 to +0.07 |
| 3b. With − without, on programs that pass | 6 | −0.10 | −0.19 to +0.00 |
| 4a. − D (3 seeds), per sample | 10 | −0.12 | −0.23 to −0.03 |
| 4b. − D, on programs that pass | 6 | −0.31 | −0.52 to −0.13 |
| 5a. − prompted, per sample | 10 | +0.04 | −0.04 to +0.13 |
| 5b. − prompted, on programs that pass | 6 | −0.57 | −0.77 to −0.37 |

Pooled comparisons on programs that pass use the 6 tasks where every
writer of both groups has an edited program.

Reported alongside:

| Writer | − base | − three collections, same seed | Samples passing (10 tasks) | Copy designs among them |
|---|---|---|---:|---:|
| Seed 42 | +0.11 (+0.02 to +0.18) | −0.03 (−0.19 to +0.10) | 56% | 0% |
| Seed 43 | +0.08 (−0.08 to +0.24) | −0.18 (−0.35 to −0.01) | 41% | 0% |
| Seed 44 | +0.09 (−0.00 to +0.21) | −0.08 (−0.16 to −0.01) | 54% | 0% |

On the 4 dev tasks (reported, not a gate) 27 of seed 42's 64 samples pass
(base 30, three-collection seed 42 18), none of them copy designs. Within
tasks (`hist2_design_within.py`), their in-place programs score +0.11,
+0.08 and +0.09 above the base writer's.

What this says:

- **The pass rate comes back, but the gain goes.** Two of the three seeds
  pass the initial checks about as often as the base writer (56% and 54%,
  against 58%; the three-collection writers 32% to 42%). Their gain on
  programs that pass shrinks to +0.06, about a third of the
  three-collection writers' +0.17, so per sample nothing is gained (+0.00).
- **The writers stop copying altogether.** None of their 241 passing eval
  programs is a copy design. The correctness pairs mostly reject failing
  copy programs, and the writers drop the design along with the failures.
- **Training on a rule for correct code and on the editor's preferences
  pull apart here.** Every history-suite writer so far trades pass rate
  for ease of change. Adding correctness pairs moves along that trade-off;
  it does not get both.

## Limits

- Two fresh collections and one training seed each: the seed spread of D
  (+0.24 to +0.45 against base) is as large as the gap between D and the
  fresh writers, so the comparison with D rests on pooling. The
  three-collection writers, three seeds on all the pairs, give the same
  answer.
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

Three collections together (from `harness/`, then `scripts/` as above):

```bash
cat runs/rtx5070_pc/dpo/hist2_dpo{,_f16,_f32}.jsonl > runs/rtx5070_pc/dpo/hist2_dpo_all3.jsonl
for s in 42 43 44; do   # writers hist2_rpo_d_all3, _all3_s43, _all3_s44
  .venv/bin/python -m harness.train_dpo runs/rtx5070_pc/dpo/hist2_dpo_all3.jsonl \
    --model <Qwen2.5-Coder-7B-Instruct> --output-dir <adapters>/<writer> \
    --max-length 3200 --nll-weight 1 --learning-rate 3e-5 --epochs 3 --seed $s
  # serve, then collect with configs/rtx5070_hist2_eval_<writer>.yaml
done
A=_hist2_rpo_d_all3,_hist2_rpo_d_all3_s43,_hist2_rpo_d_all3_s44
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group base=base --group all3=$A
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group d=_hist2_rpo_d,_hist2_rpo_d_s43,_hist2_rpo_d_s44 --group all3=$A
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group fresh=_hist2_rpo_d_f16,_hist2_rpo_d_f32 --group all3=$A
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group prompted=_hinted --group all3=$A
```

Correctness pairs added (from `harness/`, then `scripts/` as above):

```bash
P=runs/rtx5070_pc/dpo
uv run python scripts/correctness_pairs.py --config configs/rtx5070_hist_train_hints2.yaml \
  --tasks-from $P/hist2_dpo.jsonl --out $P/hist2_corr.jsonl
for f in f16 f32; do
  uv run python scripts/correctness_pairs.py --config configs/rtx5070_hist_train_hints2_$f.yaml \
    --tasks-from $P/hist2_dpo_$f.jsonl --out $P/hist2_corr_$f.jsonl
done
cat $P/hist2_dpo_all3.jsonl $P/hist2_corr.jsonl $P/hist2_corr_f16.jsonl $P/hist2_corr_f32.jsonl \
  > $P/hist2_dpo_all3c.jsonl   # 439 pairs
for s in 42 43 44; do   # writers hist2_rpo_d_all3c, _all3c_s43, _all3c_s44
  .venv/bin/python -m harness.train_dpo runs/rtx5070_pc/dpo/hist2_dpo_all3c.jsonl \
    --model <Qwen2.5-Coder-7B-Instruct> --output-dir <adapters>/<writer> \
    --max-length 3200 --nll-weight 1 --learning-rate 3e-5 --epochs 3 --seed $s
  # serve, then collect with configs/rtx5070_hist2_eval_<writer>.yaml
done
C=_hist2_rpo_d_all3c,_hist2_rpo_d_all3c_s43,_hist2_rpo_d_all3c_s44
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group base=base --group all3c=$C
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group all3=$A --group all3c=$C
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group d=_hist2_rpo_d,_hist2_rpo_d_s43,_hist2_rpo_d_s44 --group all3c=$C
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group prompted=_hinted --group all3c=$C
```
