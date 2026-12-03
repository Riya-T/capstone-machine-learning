# Why some programs take undo and others don't

History suite, eval tasks, 2026-12-02 and 03. The question: why do the
trained writer's programs that our classifier calls copy designs edit worse
than its in-place programs (final report §7.3)? Undo is the first change
of sequence s1 on every eval task, and the change that decides most scores.

**Answer.** Undo fails when a composite method (consolidate, close_vault,
merge_locks) does its work by calling the class's other state-changing
methods (withdraw, deposit). The editor adds undo by saving the whole state
once in each method that holds state-changing code, after that method's
checks. A composite built from other state-changing calls then saves
several times per call, or saves before checks that sit in the method it
calls. Pasting the called methods' code into the composite gives undo on 10
of 26 programs, against 0 of 26 (+0.38, +0.10 to +0.58, p = 0.002). 74% of
D's copy-labelled trials are on programs built this way, against 32% of
its in-place ones.

What stays open: among programs not built this way, those with public state
attributes get undo far less often than those with private ones, but making
the attributes private barely helps. What else those programs lack is not
identified.

The observational split and the first explanation were found after the
results. Each of the three probes was fixed in `docs/progress_report.md`
before it ran ("Why the trained writer's copy programs edit worse").

## 1. What the programs show (post hoc)

*Nested*: some public method calls another public method of the class that
changes state. Trials of every history-suite eval writer's passing, edited
programs; "undo works" counts the trials that reach the undo change.
Writers: base; prompted (base with the worked example); D (3 seeds);
other trained (second round ×3, fresh collections f16 and f32, all three
collections ×3, all three + correctness pairs ×3); control (fine-tuning on
the same programs).

| Writers | Copy label | Nested | Trials | Undo works, when reached | Mean score |
|---|---|---|---:|---:|---:|
| base | plain | no | 62 | 0 of 49 (0%) | 0.29 |
| base | plain | yes | 80 | 0 of 65 (0%) | 0.31 |
| prompted | copy | no | 56 | 11 of 50 (22%) | 0.75 |
| D | plain | no | 116 | 49 of 105 (47%) | 1.14 |
| D | plain | yes | 54 | 1 of 41 (2%) | 0.28 |
| D | copy | no | 42 | 11 of 39 (28%) | 1.00 |
| D | copy | yes | 122 | 0 of 106 (0%) | 0.37 |
| other trained | plain | no | 656 | 112 of 569 (20%) | 0.64 |
| other trained | plain | yes | 258 | 1 of 209 (0%) | 0.32 |
| other trained | copy | no | 80 | 27 of 71 (38%) | 0.93 |
| other trained | copy | yes | 186 | 0 of 145 (0%) | 0.28 |
| control | plain | no | 36 | 2 of 31 (6%) | 0.42 |
| control | plain | yes | 56 | 0 of 43 (0%) | 0.27 |
| control | copy | no | 8 | 1 of 6 (17%) | 0.38 |
| control | copy | yes | 26 | 0 of 22 (0%) | 0.35 |

- Over all writers, undo works in 2 of 631 trials on nested programs and
  213 of 920 (23%) on the others.
- Share of trials on nested programs: D 74% of copy-labelled, 32% of
  in-place; the other trained writers 70% and 28%.
- Nested − not nested, within writer and task (bootstrap over cells):

  | Writers | Undo works | Score | Cells |
  |---|---|---|---:|
  | D | −0.52 (−0.66 to −0.37) | −0.86 (−1.16 to −0.57) | 12 |
  | Trained | −0.42 (−0.51 to −0.33) | −0.71 (−0.89 to −0.53) | 44 |
  | All | −0.38 (−0.47 to −0.29) | −0.65 (−0.83 to −0.48) | 49 |

- Holding nesting fixed, the copy label makes no difference to the score
  (trained writers, copy − in place: −0.07, −0.33 to +0.20 when not nested;
  +0.04, −0.03 to +0.12 when nested).

**A second property: where the state lives.** Among not-nested programs,
the trained writers' programs whose state attributes (the ones `__init__`
sets on self) are all private get undo in 182 of 454 trials (40%), those
with a public one in 17 of 330 (5%). Within writer and task: +0.13 (+0.04
to +0.23) for undo, +0.19 (+0.02 to +0.39) for the score, 29 cells. The
share of a writer's trials on programs that are both not nested and
private goes with its mean score over the 17 writers (correlation 0.86):

| Writer | Trials | Not nested, all private | Mean score |
|---|---:|---:|---:|
| base | 142 | 0% | 0.30 |
| prompted | 56 | 100% | 0.75 |
| D seeds 42, 43, 44 | 102, 128, 104 | 31%, 47%, 54% | 0.59, 0.75, 0.75 |
| Second round, 3 seeds | 98, 106, 106 | 59%, 53%, 64% | 0.87, 0.73, 0.87 |
| Fresh collections f16, f32 | 112, 116 | 36%, 19% | 0.43, 0.50 |
| All three collections, 3 seeds | 112, 94, 86 | 32%, 38%, 28% | 0.48, 0.54, 0.51 |
| All three + correctness pairs, 3 seeds | 130, 88, 132 | 3%, 11%, 2% | 0.41, 0.26, 0.34 |
| Control (fine-tuning) | 126 | 11% | 0.33 |

The correctness-pair writers rarely nest (13% to 30% of the trials that
reach undo) but write public state (60% to 86%).

## 2. Three probes

Each probe takes passing eval programs, makes variants that differ in one
respect, and has the history-suite eval editor (`rtx5070_hist2_eval.yaml`,
the 14B editor, 5 turns) do the first change of s1 (undo) once per
variant, with the same seed for every variant of a program. The answers
are cached in one store, so a variant run twice replays exactly.
Comparisons: the share of programs whose undo works, paired by program,
with a 95% bootstrap over tasks and an exact sign test on the discordant
programs.

| Probe | Programs | Edit | Undo works | Difference | Sign test |
|---|---|---|---|---|---|
| Nesting | 30 of D's nested programs, 8 tasks | composites call a private copy of each method instead of the public one | 0 → 0 of 30 | +0.00 (+0.00 to +0.00) | p = 1 |
| Privacy | 28 not-nested programs with public state, 10 tasks, every writer but the prompted one | an underscore added to every state attribute | 1 → 3 of 28 | +0.07 (+0.00 to +0.17) | p = 0.63 |
| Inline | the nesting probe's 26 that can be inlined | the called methods' code pasted into each composite | 0 → 10 of 26 | +0.38 (+0.10 to +0.58) | p = 0.002 |

**Nesting probe.** Each public state-changing method that another method
calls is split into a public method that only forwards its arguments and a
private method with the body. In the placebo the composites still call the
public method; in the treatment they call the private one. Stored eval
trials of the originals: 0 of 30.

- 28 of the 30 treated programs are not nested and private. On the same
  tasks, the trained writers' not-nested private programs get undo often
  enough that 11.7 of the 24 comparable programs should have worked
  (canal_locks has none). The chance of 0 at those rates is 5 × 10⁻⁸.
- The editor's visible checks passed on 14 treated programs against 7
  placebos (9 programs one way, 2 the other); the hidden undo tests then
  failed. Most often failed: `test_each_undo_goes_one_call_further_back`
  (7 placebo, 10 treatment), `test_failed_calls_are_not_recorded` (4, 5).

**Privacy probe.** All 4 successes are on programs of one correctness-pair
writer (seed 42): private on grain_silos, coin_vaults and server_racks,
original on another grain_silos program. Stored eval trials of the
originals: 0 of 28.

**Inline probe.** Every statement in a public method that calls another
state-changing method (public or private) is replaced by that method's
code with the arguments filled in; private helpers that nothing calls any
more are removed; the rest of the text is unchanged. 4 of the 30 programs
are left out because a called method returns early. The placebo is the
nesting probe's placebo file, replayed from the cache (all 26 outcomes
identical).

- Per task: coin_vaults 4 of 6, grain_silos 4 of 6, spare_parts 1 of 2,
  museum_galleries 1 of 6, canal_locks 0 of 3, and 0 of 1 each on
  rehearsal_setlists, server_racks and tour_itineraries. D seeds 42, 43, 44:
  5 of 9, 3 of 11, 2 of 6.
- On the same 26: the rename 0, the stored eval trials 0.
- Budget run out: 5 inlined against 20 placebos; 8 of the 10 successes took
  one editor answer.
- The inlined programs are longer, since each composite repeats the checks
  it used to call. That is not separated from the composition.

## 3. What the editor writes

The program after the undo step, labelled by its undo:

- **state save:** undo assigns a saved copy back to a whole state
  attribute;
- **opposite:** undo calls the class's own state-changing methods to do
  the opposite of the recorded call;
- **entries:** undo edits single entries.

Stored eval trials of every writer (`undo_designs.py stored`):

| Original program | State save | Opposite | Entries |
|---|---|---|---|
| Nested | 2 of 421 | 0 of 163 | 0 of 42 |
| Not nested, all private | 194 of 407 (48%) | 0 of 32 | 1 of 75 |
| Not nested, some public | 18 of 217 (8%) | 0 of 54 | 0 of 130 |

(10 programs did not parse; none got undo.) Undo works almost only with the
state save, and on nested programs not even with it. None of the 528
not-nested programs has a public method calling a private state-changing
method, so the stored data cannot tell "calls the public method" from
"built from other state-changing calls". The nesting probe created exactly
that combination, and it behaved like nesting.

The probes (`undo_designs.py probe`; edited programs saved by `run`, or by
`run --replay` for the nesting and privacy probes, which reproduced all 60
and 56 stored outcomes):

| Probe, arm | State save | Opposite | Entries | Unparsable |
|---|---|---|---|---|
| Nesting, placebo | 0 of 20 | 0 of 6 | 0 of 4 | |
| Nesting, treatment | 0 of 17 | 0 of 8 | 0 of 5 | |
| Privacy, original | 1 of 12 | 0 of 5 | 0 of 10 | 0 of 1 |
| Privacy, private | 3 of 16 | 0 of 6 | 0 of 4 | 0 of 2 |
| Inline, placebo | 0 of 18 | 0 of 5 | 0 of 3 | |
| Inline, inlined | 10 of 19 | 0 of 3 | 0 of 4 | |

Reading the treated programs of the nesting probe shows where the save
went: into the private body (`_withdraw`, `_deposit`), so one composite
call saves several times, or first in the one-line public method that
forwards to it, before the checks, so failed calls are recorded.

## Reproduce

From `harness/scripts` inside WSL, with `PYTHONPATH=.` and
`../.venv/bin/python`. `observe`, `prepare` and `undo_designs.py stored`
need the 4 eval tasks' files from before c066f99 (`git checkout c066f99^ --
harness/tasks/{coin_vaults,grain_silos,rehearsal_setlists,server_racks}`,
restored afterwards with `git checkout HEAD -- ...`), as every
history-suite eval comparison does; so do the probe runs.

```
python nesting_probe.py observe
python nesting_probe.py prepare --kind nesting   # also privacy, inline
python nesting_probe.py run --kind nesting       # GPU; answers cached in --store
python nesting_probe.py run --kind nesting --replay   # edited programs of finished trials
python nesting_probe.py report --kind nesting
python undo_designs.py stored
python undo_designs.py probe --kind inline
```

Variants, manifests, trials and edited programs:
`harness/results/nesting_probe/`, `privacy_probe/`, `inline_probe/`.
