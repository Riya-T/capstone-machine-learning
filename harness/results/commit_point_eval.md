# The commit point on the eval tasks

History suite, 2026-12-07 to 10. The comparisons were fixed in
`docs/progress_report.md` before each run ("Commit-pair writer and commit
hint", "Commit-pair writer seed 42"). The commit point comes from the train-task labels in
`counterfactual/` (final report §7.10). The same programs rewritten so that
copy-on-write stores the copy through one private method,
`self._commit(new)`, get undo from the 14B editor in 121 of 156 trials,
against 25 of 155 for copy-on-write alone.

**Answer.** Two ways of giving the writer the commit point, two answers:

- **A prompt carries it.** The original writer with our copy example,
  changed only to store the copy through `self._commit(new)`, puts a commit
  point in every sample. Where it passes the initial checks the editor
  adds undo in 54 of 62 trials, and the writer's programs get through 1.83
  changes before the first failure, against 0.73 with the copy example
  (+1.10, +0.45 to +1.70). But on 5 of the 10 tasks none of its programs
  passes.
- **Matched pairs do not teach it.** D's recipe on 69 pairs of the same
  train program with and without the commit point gives a writer that
  gains as much as D (+0.20 over the original writer, +0.02 to +0.40),
  but none of its programs has a commit point, even for the prompts it was
  trained on (1 of 128).
- **Nor does the writer's own code.** Fine-tuned on 40 of its own
  commit-point programs (written with the hint on the train tasks), the
  writer writes a commit point in none of its 158 eval samples, nor in
  any of 127 on the train tasks it was trained on, and gains nothing
  (+0.07, −0.02 to +0.16; section 3).
- **It is not one editor's habit.** With Phi-4, of another model family,
  as the editor, the commit point helps on the same train programs (+0.38,
  +0.22 to +0.58) and on the eval tasks (+0.64, +0.01 to +1.20), about
  half as much as with the 14B, because Phi-4 does better on copy programs
  by itself (section 5).

All comparisons: paired task bootstrap (20,000 resamples, seed 20261105,
`scripts/hist2_seed_pool.py`), on the programs that pass the initial checks
(tasks where both writers have some) and per writer sample (all 10 tasks;
a sample that fails the initial checks counts 0). The 4 eval tasks' files
from before c066f99, as for every history-suite eval.

## 1. Commit hint

`configs/rtx5070_hist2_eval_hinted_commit.yaml`: the copy-hint control
(`rtx5070_hist2_eval_hinted.yaml`), its worked example changed only so the
copy is stored by `self._commit(new)` through a three-line private method.
No training.

| Comparison | On programs that pass | Per writer sample |
|---|---|---|
| H1. Commit hint − copy hint (primary) | 1.83 against 0.73, **+1.10 (+0.45 to +1.70)**, 5 tasks | **+0.40 (+0.03 to +0.83)** |
| H2. Commit hint − original writer | 1.83 against 0.26, +1.57 (+1.01 to +2.01), 5 tasks | +0.37 (−0.02 to +0.80) |
| Commit hint − D, seed 42 | 2.17 against 0.61, +1.56 (+1.39 to +1.71), 4 tasks | +0.32 (−0.07 to +0.76) |
| Commit hint − commit-pair writer | 2.17 against 0.73, +1.44 (+1.23 to +1.62), 4 tasks | +0.26 (−0.07 to +0.64) |

Against the original writer, on the 5 tasks (`eval_compare.py`):

| Task | Passing samples | Changes before the first failure | First change works | Whole sequence works |
|---|---|---|---|---|
| bike_docks | 8/16 → 7/16 | 0.00 → 1.79 | 0% → 93% | 0% → 36% |
| museum_galleries | 7/16 → 13/16 | 0.29 → 1.75 | 29% → 75% | 0% → 38% |
| recipe_binder | 1/16 → 1/16 | 0.00 → 0.50 | 0% → 50% | 0% → 0% |
| server_racks | 10/16 → 8/16 | 0.50 → 2.50 | 50% → 100% | 0% → 69% |
| spare_parts | 14/16 → 12/16 | 0.50 → 2.62 | 50% → 94% | 0% → 81% |
| All 5 | 50% → 51% | 0.26 → 1.83 | 26% → 82% | 0% → 45% |

Undo, when the sequence reaches it (`reflect_mechanism.py`, every task with
passing programs): original writer 0 of 116, copy hint 11 of 50, commit
hint 54 of 62.

**Passing samples per task** (post hoc):

| Task | Original | Copy hint | Commit hint |
|---|---:|---:|---:|
| bike_docks | 8/16 | 3/16 | 7/16 |
| canal_locks | 13/16 | 1/16 | 0/16 |
| coin_vaults | 11/16 | 1/16 | 0/16 |
| grain_silos | 10/16 | 3/16 | 0/16 |
| museum_galleries | 7/16 | 6/16 | 13/16 |
| recipe_binder | 1/16 | 1/16 | 1/16 |
| rehearsal_setlists | 5/16 | 1/16 | 0/16 |
| server_racks | 10/16 | 2/16 | 8/16 |
| spare_parts | 14/16 | 11/16 | 12/16 |
| tour_itineraries | 14/16 | 2/16 | 0/16 |
| All | 92/158 | 31/160 | 41/160 |

On the five tasks where no commit-hint program passes, almost every program
fails the tests of the one method that moves everything from one container
into another and removes the source: merge on canal_locks,
rehearsal_setlists and tour_itineraries (16 of 16 failing programs each),
consolidate and close on coin_vaults (14 of 16), demolish on grain_silos
(14 of 16). Without the hint the writer builds that method out of calls to
its own public methods, which the hint forbids and which defeats undo
(`undo_mechanism.md`).

## 2. Commit-pair writer

D's recipe (DPO+NLL, weight 1, lr 3e-5, 3 epochs, seed 42; length check
4,096) on `hist2_commit` (69 pairs, `data/history-v1`): each train program's
commit version against its original, the editor's scores deciding (68 choose
the commit version). 26 steps; on the last batch reward accuracy 1.0,
reward margin 4.7. `configs/rtx5070_hist2_eval_hist2_commit.yaml`.

| Comparison | On programs that pass | Per writer sample |
|---|---|---|
| K1. − original writer (primary) | 0.50 against 0.31, **+0.20 (+0.02 to +0.40)** | +0.11 (+0.01 to +0.22) |
| K2. − D, seed 42 | 0.50 against 0.55, −0.05 (−0.23 to +0.17) | +0.05 (−0.09 to +0.21) |
| K3. − copy-pair writer, seed 42 | 0.50 against 0.35, +0.16 (−0.07 to +0.41) | +0.10 (−0.01 to +0.23) |

9 tasks with passing programs. It passes the initial checks in 60% of
samples (original writer 64%, D 42%).

**Designs** (`commit_counterfactual.py designs`):

| Writer | Passing eval programs | Commit point | Copy-on-write | All samples with a commit point |
|---|---:|---:|---:|---:|
| Original | 92 | 0 | 0 | 0 of 158 |
| D, seed 42 | 60 | 0 | 0 | 0 of 160 |
| Copy hint | 31 | 0 | 31 | 0 of 160 |
| Copy-pair writer | 81 | 0 | 0 | 0 of 160 |
| Commit-pair writer | 87 | 0 | 0 | 0 of 160 |
| Commit hint | 41 | 41 | 0 | 160 of 160 |

On its own training prompts (the 16 train tasks, plain prompt, 8 samples
each, `configs/rtx5070_hist2_train_hist2_commit.yaml`) the commit-pair
writer has a commit point in 1 of 128 samples; on the dev tasks in 0 of 63.

What it learned instead (post hoc): `copy.deepcopy` in 99 of its 160 eval
programs (D 79, original writer 0), mostly in getters that return a copy
(85 such returns; D 73), a few methods that store a copy back on the object
(14; D 17). On the mechanism line of `hist2_reflect.md`, 25% of its trials
are on programs that are not nested and keep their state private; the line
predicts 0.49 and it scores 0.50. Undo works in 9 of the 104 trials that
reach it.

## 3. Hint distillation

Planned in `docs/progress_report.md` before the run ("Hint distillation").
The original writer with the commit hint on the 16 train tasks
(`configs/rtx5070_hist2_train_hinted_commit.yaml`, 16 samples each, up to
the initial checks): 255 of 256 samples have a commit point and 40 pass, from
11 tasks. Those 40 programs, each with the plain prompt
(`scripts/sft_programs.py`), trained the writer with the correctness-only
recipe (`harness.train_sft`, lr 3e-5, 3 epochs, seed 42; 15 steps, final
loss 0.12). Eval with the plain prompt: run 20261208T152347Z-72cc78
(`configs/rtx5070_hist2_eval_hist2_distill.yaml`).

| Comparison (fixed beforehand) | On programs that pass | Per writer sample |
|---|---|---|
| S1. Distilled − original (primary) | +0.07 (−0.02 to +0.16) | −0.00 (−0.05 to +0.05) |
| S2. − correctness-only SFT | +0.05 (−0.04 to +0.15) | +0.01 (−0.04 to +0.08) |
| S3. − commit-pair writer | −0.13 (−0.37 to +0.09) | −0.11 (−0.25 to +0.01) |
| S4. − commit hint | −1.88 (−2.06 to −1.71; 4 tasks) | −0.37 (−0.84 to +0.05) |

- **Designs:** a commit point in 0 of 158 samples; its 74 passing
  programs are all of the other designs.
- **Correctness:** 51% of samples pass the initial checks (original
  64%; −12 points, −21 to −3).
- **Mechanism** (`scripts/reflect_mechanism.py`): 17% of its trials are on
  programs with all state private and no nesting (original 0%), undo
  works in 5 of the 102 trials that reach it (original 0 of 116), mean
  0.37 against 0.44 predicted by the share line.

By the reading fixed beforehand, the design so far only comes from the
prompt.

**On its own prompts** (planned after its first 6 eval samples, before any
other result; "Distilled writer on its own prompts"). The distilled writer
with the plain prompt, up to the initial checks
(`configs/rtx5070_hist2_train_hist2_distill.yaml`, 8 samples on each of
the 16 train tasks; `rtx5070_hist2_dev_hist2_distill.yaml`, 16 on each of
the 4 dev tasks), designs by `commit_counterfactual.py designs`:

| Writer | Samples with a commit point | Passing programs | Of them commit point |
|---|---:|---:|---:|
| Distilled, train tasks | 0 of 127 | 61 | 0 |
| Distilled, dev tasks | 0 of 64 | 28 | 0 |
| Commit-pair writer, train tasks | 1 of 128 | 73 | 1 |
| Original writer, dev tasks | 0 of 64 | 30 | 0 |

None on either, so by the reading fixed beforehand 40 programs did not
teach the design, not even for the 11 train tasks whose prompts it was
fine-tuned on.

## 4. Commit hint with helpers

Planned in `docs/progress_report.md` before the run ("Commit hint with
helpers"). The commit hint's example restructured so that each check and
change is a private helper on the copy (`_check`, `_put`, `_take_all`),
and `put` and `move_all` are built from them on one copy before
`self._commit(new)` (`configs/rtx5070_hist2_eval_hinted_commit2.yaml`).
Gate on the 16 train tasks, 16 samples each, up to the initial checks
(`configs/rtx5070_hist2_train_hinted_commit2.yaml`): it goes to the eval
tasks only if more than 40 samples pass (the first commit hint's count)
and at least 90% have a commit point.

| Hint | Samples with a commit point | Passing | Tasks with none passing |
|---|---:|---:|---:|
| Commit | 255 of 256 | 40 | 5 |
| Commit with helpers | 256 of 256 | 25 | 6 |

The gate fails on correctness, so the eval was skipped. Helpers keep the
design in every sample but do not make the composites correct.

## 5. A second editor

Planned in `docs/progress_report.md` before the run ("Second editor on the
commit point"). Every result above uses one editor, Qwen2.5-Coder-14B, of
the writer's own model family.

**A. The commit hint's eval programs, edited by Phi-4.** The same stored
programs as section 1, edited by Phi-4 (14B, Microsoft) with its reply
settings (`configs/rtx5070_hist2_eval_hinted_commit_phi4.yaml`; run
20261210T173505Z-e67b04, 166 steps, no infrastructure errors). The copy
hint and the original writer had been edited by Phi-4 before.

| Both edited by Phi-4 (fixed beforehand) | On programs that pass (5 tasks) | Per writer sample (10 tasks) |
|---|---|---|
| P1. Commit hint − copy hint (primary) | **+0.64 (+0.01 to +1.20)** | +0.32 (+0.02 to +0.66) |
| P2. Commit hint − original | +1.57 (+0.94 to +2.09) | +0.31 (−0.08 to +0.72) |

| Writer, 5 tasks | Changes before the first failure, Phi-4 | The 14B | Undo works when reached, Phi-4 | The 14B |
|---|---:|---:|---:|---:|
| Original | 0.28 | 0.26 | 3 of 111 | 0 of 116 |
| Copy hint | 1.21 | 0.73 | 19 of 54 | 11 of 50 |
| Commit hint | 1.84 | 1.83 | 50 of 60 | 54 of 62 |

(Undo counts are over every task with passing programs.) P1 is above 0, so
the commit point helps an editor of another family on new tasks too. The
gain is smaller than the 14B's because Phi-4 does better on the copy
hint's programs, not worse on the commit hint's.

**B. The same train programs, edited by Phi-4.** The original, copy and
commit versions of the programs in `counterfactual/`, edited by Phi-4 on
the same sequences with the same seeds (`scripts/editor_counterfactual.py
run`, `configs/rtx5070_hist_train_hints2_phi4.yaml`, its own label store;
2026-12-10, 11:48 to 19:00, no infrastructure errors). Each program got
all three versions before the next. The run stopped at the report
deadline after 52 of the 80 programs (15 tasks, 312 trials,
`counterfactual/phi4_trials.jsonl`).

`editor_counterfactual.py report` (mean changes before the first failure
per program, bootstrap over the 15 tasks, exact sign test):

| Phi-4 (fixed beforehand) | Difference | Programs better / worse / tied | Sign test |
|---|---|---|---|
| Q1. Commit − copy (primary) | **+0.38 (+0.22 to +0.58)** | 32 / 10 / 10 | p = 0.0009 |
| Q2. Copy − original | +0.54 (+0.34 to +0.74) | 36 / 6 / 10 | p < 0.0001 |
| Q3. Commit − original | +0.92 (+0.74 to +1.11) | 45 / 0 / 7 | p < 0.0001 |
| The 14B on the same 52: commit − copy | +0.75 (+0.52 to +0.95) | 39 / 3 / 10 | p < 0.0001 |

| Version, 52 programs | Changes before the first failure, Phi-4 | The 14B | Undo works when reached, Phi-4 | The 14B |
|---|---:|---:|---:|---:|
| Original | 0.43 | 0.43 | 5 of 90 | 2 of 95 |
| Copy | 0.97 | 0.68 | 45 of 96 | 17 of 102 |
| Commit | 1.36 | 1.43 | 71 of 96 | 83 of 103 |

Where Phi-4 saves the state, per public method that works on a copy, in
its cached answers with an undo method (the 14B's, on all 80 programs, in
brackets):

| Version | Answers | Before a check that raises | After the checks, before the store | After the store | No save |
|---|---:|---:|---:|---:|---:|
| Copy | 94 | 41% (63%) | 59% (20%) | 0% (17%) | 0% |
| Commit | 178 | 8% (7%) | 83% (91%) | 9% (2%) | 1% |

Q1 is above 0, so on the same programs the commit point helps an editor
of another family too: by the rule fixed beforehand, the effect belongs to
the code. It is half the 14B's gain, for the same reason as in part A.
Phi-4 already saves the state in the place that works on most copy
methods (59%, against the 14B's 20%), so it gets further on the copy
versions. With the commit point, the two editors do about equally well.
