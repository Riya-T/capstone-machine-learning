# Partial credit as a tie-break for training pairs (Nexus cluster)

Run from 2026-11-21 to 2026-11-30 on the UMIACS Nexus class cluster.

The editing score counts how many changes in a row the editor completes
before the first failure. With 3 changes and one trial per sequence, a
program can only score 0 to 3, and most programs score 0. So most pairs of
programs tie, and the scorer can't use them for training.

The question was whether a finer score gives the writer more useful
training pairs. The finer score adds partial credit for the change that
failed, from the share of its hidden tests that pass. Failing an
existing-behaviour test counts twice as much as failing a new-feature test.

**Result:** no effect. A writer trained with the extra pairs completes
−0.01 changes before the first failure compared with a writer trained
without them (95% interval −0.16 to +0.12). It needed an interval above 0
to count as better. The baseline itself did not repeat the earlier PC
result: the earlier DPO+NLL writer's recipe (setting D) gained +0.05 over
the untrained writer here, against +0.24 and +0.43 on the PC.

## What was done

1. **Collected training data with two trials per program.**
   `configs/nexus_hist_train_hints2.yaml`: the hint2 train collection of
   the PC (16 train tasks, 16 samples, 5 editor turns), with 2 trials per
   sequence instead of 1. Slurm job 8502906, 11 h 53 min, no infra errors:
   76 passing programs on 15 tasks, 448 editing steps. Training pairs use
   only the first trial; the second trial is only for checking.
2. **Filled in the missing test results.** 116 steps where the editor ran
   out of turns had never been run against the hidden tests. The backfill
   ran them, with no model calls (`scripts/partial_credit.py backfill`,
   job 8546438). Results are kept beside the store, which is unchanged.
3. **Checked whether partial credit carries signal.** Does the finer score
   on one half of the trials predict the 0-3 score on the other half?
   (`analyze`, mean form, existing tests ×2.)

   | Halves | Pairs the 0-3 score ties, ordered by partial credit: agreement |
   |---|---:|
   | trial 1 → trial 2 | 59% (13 of 22), interval 40% to 81% |
   | trial 2 → trial 1 | 58% (19 of 33), interval 38% to 71% |
   | undo sequence → other sequence | **68% (34 of 50), interval 60% to 76%** |

   50% would mean no signal. The clearest signal is on the undo sequence,
   where almost every program scores 0. Against trial-to-trial noise it is
   positive but not settled.
4. **Chose how to use it.** `scripts/partial_credit.py gap-sweep`: build
   pairs from trial 1 at several gaps, then check each pair against trial
   2's 0-3 score.

   | Design | Gap | Pairs | 0-3 pairs dropped | From 0-3 ties | Agreement |
   |---|---:|---:|---:|---:|---:|
   | 0-3 score only | 1 | 89 | – | – | 75% |
   | Partial credit decides every pair | 1.0 | 43 | 47 | 1 | 65% |
   | Partial credit decides every pair | 0.25 | 114 | 17 | 42 | 69% |
   | **0-3 score, ties broken by partial credit** | **0.25** | **131** | **0** | **42** | **72%** |

   Letting partial credit decide every pair throws away reliable 0-3 pairs.
   So it is used only to break ties (`scorer.tiebreak`, min gap 0.25). The
   42 added pairs agree 60% of the time (9 of 15).
5. **Trained two writers that differ only in those 42 pairs.** Both use the
   same collection, base model and settings as setting D (DPO+NLL, NLL
   weight 1, lr 3e-5, 3 epochs, beta 0.1, LoRA r16, seed 42), with
   `scripts/train_nexus.sbatch`:
   - **Coarse:** 89 pairs (`configs/nexus_hist_train_hints2_aggregate.yaml`), job 8548039.
   - **Tie-break:** the same 89 plus 42 tie-broken pairs, 131 in total
     (`configs/nexus_hist_train_hints2_tiebreak.yaml`), job 8548040.

   Both trained normally: final-epoch DPO loss 0.35 and 0.34, with 92% of
   pairs ranked correctly. Base model revision `c03e6d3`, llama.cpp b12613,
   Q4_K_M with the base writer's quant types. Build records:
   `runs/writers/hist2_*_nexus/build.txt`.
6. **Checked they still write working code** on the 4 dev tasks (the dev
   gate: at least two thirds of the untrained writer's working programs).
   Untrained 24 of 64, coarse 22, tie-break 23. Both passed.
7. **Evaluated all three writers** on the 10 history-suite eval tasks
   (`configs/nexus_hist2_eval*.yaml`; editor_v3, 5 turns, 1 trial per
   sequence, up to 8 programs per task). Jobs 8642018 (untrained),
   8642019 (coarse) and 8642020 (tie-break), run one after another, 5 to 6
   hours each, no infra errors. The success rule was written into the
   tie-break config before any eval trial.

## Results

Paired over the 9 tasks where every writer has a passing program
(recipe_binder has none for the untrained writer). Intervals resample
tasks (20000 resamples, `scripts/eval_compare.py`).

| Comparison | Changes before first failure | First change works | Passing initial tests |
|---|---:|---:|---:|
| **Tie-break − coarse** | **−0.01 (−0.16 to +0.12)** | +1 pt (−6 to +9) | +3 pts (−12 to +19) |
| Coarse − untrained | +0.05 (−0.06 to +0.18) | +1 pt (−6 to +8) | −17 pts (−27 to −6) |
| Tie-break − untrained | +0.04 (−0.03 to +0.10) | +2 pts (−4 to +9) | −14 pts (−26 to −1) |

Means: the untrained writer completes 0.30 changes, coarse 0.35 and
tie-break 0.34. They pass the initial tests in 59%, 42% and 45% of samples.

## Reading

- **The tie-broken pairs did not help.** Partial credit does carry some
  signal, but the pairs it adds are only about 60% reliable. That is too
  noisy to change what the writer learns.
- **Training cost correctness, as on the PC.** Both trained writers pass the
  initial tests 14 to 17 points less often than the untrained writer.
  Setting D showed the same drop on the PC.
- **Setting D's gain did not repeat.** On fresh cluster data its recipe gave
  +0.05, not +0.24 or +0.43. Results vary a lot between collections and
  seeds.
- **The dev gate is a weak guide.** On the dev tasks the trained writers
  looked almost as correct as the untrained one. On the eval tasks they
  were clearly worse.

## Caveats

- **One seed, 9 tasks.** The intervals are about ±0.14 changes wide, so only
  a large effect would show. A small effect in either direction can't be
  ruled out.
- **Cluster only.** These runs can't be compared directly with the PC's
  (different GPU, Apptainer instead of Docker), so the three writers here
  are compared only with each other.
- **The gap was chosen on trial 2 of the same collection.** It is not used
  for training or evaluation.

## Reproduce

From `harness/` on the submission node. Run the collect jobs one after
another: each starts Ollama on port 11434, and they share one SQLite store.

```bash
E=ALL,OLLAMA_FLASH_ATTENTION=1,OLLAMA_KV_CACHE_TYPE=q8_0
sbatch --time=24:00:00 --export=$E scripts/collect_nexus.sbatch configs/nexus_hist_train_hints2.yaml
sbatch scripts/partial_credit_nexus.sbatch configs/nexus_hist_train_hints2.yaml   # backfill + analyze
```

On a compute node:

```bash
uv run python scripts/partial_credit.py gap-sweep --config configs/nexus_hist_train_hints2_aggregate.yaml
uv run python -m harness report --config configs/nexus_hist_train_hints2_aggregate.yaml --out runs/nexus_hist/pairs_aggregate
uv run python -m harness report --config configs/nexus_hist_train_hints2_tiebreak.yaml --out runs/nexus_hist/pairs_tiebreak
```

Train, then run the dev gate and the evals, each with `collect_nexus.sbatch`
(dev runs with `--until initial`):

```bash
sbatch scripts/train_nexus.sbatch runs/nexus_hist/pairs_aggregate/preferences.jsonl hist2_coarse_nexus \
    --nll-weight 1 --learning-rate 3e-5 --epochs 3 --beta 0.1
sbatch scripts/train_nexus.sbatch runs/nexus_hist/pairs_tiebreak/preferences.jsonl hist2_tiebreak_nexus \
    --nll-weight 1 --learning-rate 3e-5 --epochs 3 --beta 0.1
uv run python scripts/eval_compare.py --base configs/nexus_hist2_eval_coarse.yaml \
    --other configs/nexus_hist2_eval_tiebreak.yaml --bootstrap 20000
```

The trained writers were removed from Ollama after the evals to free disk.
Their adapters and build records are kept on the cluster in
`runs/writers/hist2_*_nexus/` (not in git). `train_nexus.sbatch` retrains a
writer from its pairs in about an hour, though not necessarily bit for bit.
