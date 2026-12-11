# Progress report, 2026-11-16

## The project in plain words

This section assumes no knowledge of the project. The rest of the report
gives the details.

### The question

Code is rarely written once and left alone. After a program is written,
people keep asking for changes: a new feature, a new rule, a fix. Some code
is easy to change, because it is organized so that a new feature fits in
one place. Other code is hard to change, because one small request means
touching many places, and something else breaks along the way.

AI models that write code are usually trained only to write code that works
today. Our question: **if an AI that writes code is trained on how easy its
code turned out to be to change later, does it learn to write code that is
easier to change?**

### The two AI models

- **The writer** is the model we try to improve. It is a coding model
  called Qwen2.5-Coder-7B ("7B" means it has 7 billion parameters, the
  numbers it learns). It gets a task description and writes a small Python
  program.
- **The editor** is a larger coding model of the same family
  (Qwen2.5-Coder-14B). It plays a programmer who comes along later. It gets
  the writer's program and a change request, such as "add discount codes",
  and edits the program. The editor is never trained or changed, so it
  treats every writer's code the same way. If it does better on one
  program than another, the difference comes from the code.

Both models run on one home graphics card (an RTX 5070 with 12 GB of
memory). They are stored in a compressed 4-bit form, so that both fit.

### The tasks

We wrote 60 small programming tasks, such as a bank ledger, a parking
garage, a library catalog or a shopping cart. Each task has:

- a description of the first version of the program;
- tests that check the first version works ("initial tests");
- a sequence of later change requests, 2 or 3 of them, each with its own
  tests. Some tests are shown to the editor ("public checks") and the rest
  are hidden, so the editor cannot just aim at the tests.

The tasks are split three ways, like in a school course:

- **36 training tasks** are used to collect training examples.
- **8 development ("dev") tasks** are used to choose training settings,
  like practice exams.
- **16 evaluation ("eval") tasks** are never used for training or for
  choosing settings. They are the final exam: the only fair test of
  whether a writer really got better.

Much of the early work went into making the tasks fair: fixing tests that
were wrong or unclear, so that a program fails only for real reasons.

### How a program is scored

1. The writer writes 16 versions of the program for a task.
2. The versions that pass the initial tests go on, at most 8 per task.
3. The editor applies the change requests one by one. After each change,
   all the tests run: the new feature must work, and nothing that worked
   before may break.
4. The program's score is **how many changes in a row the editor got
   done before the first failure**. On the eval tasks that is 0 to 3.
   This is the main number in this report: a higher number means code
   that was easier to change.

The editor does not give the same answer every time, so each program goes
through 2 different change sequences, 3 times each, and the results are
averaged.

### How the writer is trained

Take two working programs for the same task. If the editor clearly did
better with program A than with program B, that makes a **preference
pair**: A is preferred over B. From the 36 training tasks we collected
229 such pairs, and kept the 160 most reliable ones.

The training method is **DPO** (Direct Preference Optimization). It nudges
the writer to make programs like A more likely and programs like B less
likely. The writer has billions of parameters and the graphics card only
12 GB, so we train a small add-on to the model (a "LoRA adapter"), not the
whole model.

After training, the trained writer is compressed the same way as the
original. We checked that the conversion itself changes nothing, so any
difference in results comes from the training.

### What we compare

Five ways of producing a writer, all scored on the same 16 eval tasks with
the same editor:

1. **The original writer**, unchanged. This is the starting point.
2. **A maintainability prompt:** the original writer, asked in its
   instructions to write clean, maintainable code. This tests whether
   simply asking is enough.
3. **Ours:** the writer trained with DPO on the editing results.
4. **Static ranking:** the same training, except that programs are
   preferred by a standard code-quality formula (the Radon Maintainability
   Index) instead of by how the editor did. This tests whether a simple
   formula works as well as real editing results.
5. **Correctness-only:** the writer trained on its own working programs,
   with no preferences at all. This tests whether any gain comes simply
   from extra training on correct code.

### What we found so far

All five methods are done:

- **None of them makes the code easier to change.** The editor gets 1.43
  (original), 1.43 (maintainability prompt), 1.45 (ours), 1.35 (static
  ranking) and 1.47 (correctness-only) changes done before its first
  failure, out of 3. Those differences are smaller than the random
  variation between runs.
- **Our training does no better than plain training on the same
  programs.** The correctness-only writer saw the same working programs as
  ours, but not which ones were easier to change, and the two behave
  almost identically on every measure. So the editing results in our 160
  pairs had no effect we can detect.
- **Training on the writer's own working programs has a side effect:** it
  writes working programs more often. 64% of our writer's programs and 66%
  of the correctness-only writer's pass the initial tests, against 58% for
  the original, and both differences are too large to be chance. So this
  comes from the extra training on working code, not from our method. The
  static-ranking writer, trained on the formula's preferences, does not
  have it: only 50% of its programs pass.
- **Training too aggressively made the writer repetitive:** it kept
  writing the same few programs. A gentler setting fixed this, and that
  gentler version is the one we evaluated.
- **Comments make no difference.** We reran all five methods with every
  comment removed before the editor sees the code, and the results did not
  change. The writers rarely write comments unless asked for maintainable
  code, and our trained writer did not learn to add hints for the editor.
- **Why nothing shows up: the editor's luck.** The same program, given the
  same changes, often passes one time and fails the next. Within a task,
  95% of the differences in score come from this luck and about 4% from
  the program itself. The writer's programs are small (about 47 lines) and
  almost all built the same way, so there is little for training to find,
  and our 160 pairs mostly taught the writer to repeat them. Training
  tweaks cannot fix this; the tasks need to change (see "Why nothing shows
  up, in plain words").

- **A less random editor does not fix it.** With the editor's randomness
  turned down (temperature 0.2 instead of 0.7), the editor repeats itself
  a little more on the same changes, but which program does better still
  does not carry over to other changes. The program's share falls to 1%.
- **An editor that patches code instead of rewriting it does not fix it
  either.** Our editor model is bad at sending small edits: it finishes
  both changes 25% of the time instead of 53%, and the program's share is
  again 1%.
- **Tasks built for design to matter do not fix it with this editor.** We
  built three tasks with about 90-line programs whose bulk operations can
  either reuse the basic ones or repeat their logic, and changes that cut
  across every operation. The editor managed the main change for nearly
  every program, whichever way it was built, and failed undo for every
  program; the program's share is 0%.
- **A weaker editor does not fix it either.** A 7B editor finishes the
  first change 40% of the time instead of 72%, but which programs it fails
  on still does not carry over from one set of changes to another (program
  share 7%). A 3B editor almost never finishes a change.
- **The editor ignores the program's design unless asked to use it.** We
  wrote two programs by hand for the same spec. One changes its state
  directly. The other records every call in a log and rebuilds its state
  from it, so undo is just dropping the last entry. With the usual
  instructions, the editor wrote undo its own way for both, adding its own
  history next to the log. With one added paragraph asking it to build on
  what the program already has, it used the log: on one task, undo then
  worked 4 times in 6 for the log program and never for the other. This is
  the first case where a program's design decided whether a change worked.
  On the second task the editor broke both programs either way.
- **On the writer's own programs the new instructions help only a little.**
  Which program wins on one set of changes carries over to the other more
  often (75% instead of 59%), but the program's share is 7% and the
  held-out headroom +0.13. The writer's programs for a task all have the
  same design, so there is little for the editor to build on.
- **Programs built in different ways do not fix it either.** We had the
  writer draw its samples with a menu of 8 general design hints (an
  operation log, one method per kind of change, checks written once, a
  class per kind of thing, and so on). The programs did come out
  different, but the editor, with the new instructions, did about as well
  on all of them: the program's share is 2%, and no design did better than
  its task's average by more than chance.
- **How big the editor's edits are is not a usable label.** A program
  whose changes needed few lines or few functions on one set of changes
  needs as many as the others on the other set. Only the length of the
  editor's replies carries over a little, because it sends the whole file
  back, so shorter programs cost fewer words. That rewards short code, not
  better design.
- **An editor that has to work within the program does not fix it
  either.** Instead of the whole program, this editor sees an outline
  (every function's name, parameters and description, with the code
  hidden), asks for the code it needs, and sends back whole functions,
  which are put in place by name. Real maintainers of large codebases work
  like this. On the same 44 design-hinted programs it gets fewer changes
  done (0.94 per sequence instead of 1.23; the whole sequence works 32% of
  the time instead of 51%), and which programs it fails on is again luck:
  the program's share is 0% (0% to 4%), and the best program on one set of
  changes does no better on the other.
- **The editor hardly notices how readable a program is.** We gave it the
  same 51 dev programs as in the first dev run, made as unreadable as
  possible without changing what they do: no comments or docstrings, no
  blank lines, and private names, data attributes and local variables
  renamed to `_x1`, `a1`, `v1` and so on. Every trial used the same random
  seed as in the first run. The editor got 1.21 changes done per sequence
  instead of 1.25 (−0.04, −0.17 to +0.07), and the first change worked as
  often as before; only the whole sequence worked a little less often (47%
  instead of 53%). The writer's programs for a task differ in readability
  far less than a program and its obscured copy, so on these tasks better
  names, comments or layout from the writer cannot show up in the score.
- **A weaker editor does not rely on readable code either.** The same test
  with the 7B editor: 0.53 changes per sequence on the obscured programs
  against 0.50 on the readable ones (+0.03, −0.06 to +0.12). So readability
  is ruled out for both editors that fit on our GPU.
- **The program decides a few single changes, but a different few each
  time.** Taking one change at a time, on stock_portfolio's undo 4 programs
  always pass and 4 always fail. But in 43 of the 72 first changes on the
  train tasks every program does the same or the program explains nothing,
  and where a change does pick out programs, the task's other change picks
  others or none. So a pair's label comes from one change's edge case, not
  from a design the writer could learn to prefer.
- **A smaller writer is too weak to use.** A 3B writer, whose working
  programs might differ more, passes the initial tests with only 10 of
  its 120 dev programs (8%, against 55% for the 7B writer), and 7 of the 8
  dev tasks have at most one working program, so there is nothing to
  compare.
- **Labels as noisy as ours would hide even a preference that works.**
  The Radon writer learns its formula's preference, and it carries over:
  on pairs from the eval tasks it prefers the program the formula rates
  higher 79% of the time. Trained again with 15% of its 160 pairs swapped
  at random, it still does (75%). With 30% swapped, which makes the labels
  disagree with themselves about as often as our editing labels do, it no
  longer does (56%, 39% to 73%), and with 50% it is at chance. Its own
  programs say the same: with 15% swapped they score almost as much
  higher on the formula as the clean writer's (+0.39 against +0.43
  standard deviations), with 30% they do not move (+0.06).
- **But noise of our labels' kind does not stop training if it gets every
  pair.** Random swaps contradict each other (A over B, B over C, C over
  A). Our editing labels come from one noisy score per program, so they
  never do. A second control ranks programs by the formula plus noise
  drawn once per program, as unreliable as our editing scores (0.18).
  With dpo3's 160 pairs it is luck: one random seed carries the
  preference over (71%), another does not (58%). With every pair, 627,
  the writer prefers the higher-MI program 81% of the time, as with true
  labels, although 31% of its pairs point the wrong way. So our noise
  explains why 160 pairs were not enough to be sure; on its own it did
  not show that our labels point nowhere.
- **Our editing labels, given every pair, still teach nothing that
  carries over.** The same training on our editing labels, one mean
  editing score per program and all 634 pairs whose scores differ (the
  dpo_all writer), fits them tightly but ranks the base writer's held-out
  eval-task pairs only 54% right (49% to 61%), no better than the base
  model alone (56%). A writer that had learned their signal as well as the
  control learned the formula's would get about 65% on labels this noisy.
  With the same kind and amount of noise and the same number of pairs,
  training found the formula's preference and not ours. So what our
  editing scores share within a task does not point the same way across
  tasks.

### What is running now

Training seeds 2 and 3 of every trained writer on the original testbed
are done (finding 35). The second training round, its seeds 43 and 44 and
the 32-sample prompted control are done (findings 32 to 34), as are the
third training seed of D (finding 31), the foresight gates, which all
failed (finding 30), and the prompted control on all 10 eval tasks
(finding 29).

The second editor on the history suite is done too (finding 36,
`harness/results/hist2_second_editor.md`). DeepSeek-Coder-V2-Lite failed
the usability check. Phi-4 passed it and edited all eight writers'
programs, so Gemma 3 was not run.

The fresh-collection replication of D is done too (finding 37,
`harness/results/hist2_fresh.md`): the gain replicates on two new
collections, at about half D's size.

D's recipe on the pairs of all three collections is done too (finding 38):
three seeds gain +0.17 over the base writer, no more than one fresh
collection.

The correctness pairs (finding 39), the undo mechanism, the rewritten
programs and the hints (findings 40 to 44), the hint distillation
(finding 45), the writer
fine-tuned on the editor's chosen programs (finding 46) and the second
editor on the commit point (finding 47) are done too.

**Nothing is running now** (2026-12-10). The last run stopped at 19:08 on
12-10, after Phi-4 edited the commit-point versions. Seeds 43 and 44 of
the counterfactual, copy-pair, commit-pair and chosen-program writers were
dropped for the report deadline before they ran, so those writers have one
seed each.

### Words used in the rest of this report

- **Change sequence:** the list of later change requests for a task.
- **Trial:** one run of the editor through one change sequence for one
  program.
- **Pass rate, or initial pass:** the share of the writer's programs that
  pass the initial tests.
- **"First change works", "whole sequence works":** how often the editor
  got the first change done, or all of them.
- **95% interval:** the range the true difference most likely lies in,
  given the random variation. If it includes 0, we cannot say the
  difference is real.
- **Learning rate:** how big each training step is. Too big, and the model
  overdoes it; too small, and it barely learns.
- **dpo2, dpo3:** our two trained writers, trained with a larger and a
  smaller learning rate; dpo3 is the one evaluated.

## Who did what

What has been done on the RTX 5070 machine since 2026-10-21 (Karin): the
tasks, the training data, DPO training, serving the trained writer, and the
first held-out results. It builds on the harness (Noah), the evaluation
tool (Thoomy), and the confidence intervals, static-ranking generator and
first training code (Riya). Pull requests #6 and #7 (2026-11-10) added
tests of the DPO training loop on a tiny CPU model and the code for the
comment ablation (`editor.view_transform: strip_comments`), whose runs on
all five writers followed (2026-11-12 to 11-13). Details and reproduce
commands are in the pages linked from each section; this report collects
them in one place.

## In short

- **The full pipeline runs end to end on one 12 GB GPU:** 60 tasks, writer
  sampling, editing trials, preference pairs, DPO training, a trained writer
  served exactly like the original, and held-out evaluation.
- **All five methods are done on the 16 eval tasks, and none makes the
  code measurably easier to change.** The editor gets through 1.43 of 3
  changes before its first failure with the original writer, 1.43 with the
  maintainability prompt, 1.45 with our DPO writer, 1.35 with the
  static-ranking (Radon) writer and 1.47 with the correctness-only writer.
  Every interval against the original includes 0.
- **Our DPO writer and the correctness-only writer cannot be told apart.**
  Fine-tuning on the same programs without preferences gives the same
  results on every measure (main measure +0.03, interval −0.05 to +0.10).
  The editing outcomes in our 160 pairs add nothing detectable.
- **The one clear effect of training is not the one it aimed for, and it
  is not ours.** Both writers trained on the writer's own passing programs
  pass the initial tests more often: 64% (ours, +2 to +12 points) and 66%
  (correctness-only, +1 to +15) against 58%. The Radon writer passes less
  often (50%).
- **No result depends on comments.** With every comment and docstring
  removed before the editor sees the code, no writer's main measure moves
  by more than 0.02. On the 52 programs that had any, the editor does
  about as well without them (−0.04, interval −0.26 to +0.19).
- **The testbed cannot show an effect yet, because the labels are mostly
  the editor's randomness.** Within a task, 95% of the variance of a
  trial's score on the train tasks is the editor (temperature 0.7), 4% the
  program. The best program on one change sequence is no better than
  average on the other (+0.03), and a pair's winner on one sequence wins
  on the other only 58% of the time. dpo3 ranks pairs it never saw 55%
  correctly (97% on its training pairs). Programs are about 47 lines and
  share one design in 30 of 36 train tasks. An editor at temperature 0.2
  does not help: on the dev tasks the program share is 1% (0% to 16%) and
  the held-out headroom −0.00. Neither does an editor that sends
  SEARCH/REPLACE edits instead of whole files: the 14B editor handles the
  format poorly (whole sequence 25% against 53%, −43 to −13 points), and
  the program share is again 1% (0% to 16%).
  [Diagnostics](../harness/results/diagnostics.md).
- **The score barely notices readability at all.** With every dev program
  obscured (no comments or docstrings, meaningless names), the editor gets
  1.21 changes per sequence against 1.25 (−0.04, −0.17 to +0.07), and the
  7B editor no more (+0.03, −0.06 to +0.12). A smaller (3B) writer is no
  way out: only 8% of its dev programs pass the initial tests, too few to
  compare.
- **Noise like ours hides a preference in 160 pairs, but not in all of
  them.** Trained with 30% of its 160 pairs swapped at random, the Radon
  writer no longer prefers the higher-MI program on eval-task pairs (56%,
  39% to 73%, against 79% with true labels), and its eval programs no
  longer score higher on the formula (+0.06 SD, against +0.43). With noise
  of our labels' kind and size instead (one noisy score per program,
  reliability 0.18), 160 pairs give 58% or 71% depending on the random
  seed, and all 627 pairs give 81%, as good as true labels. dpo3 trained
  on 160. The same all-pairs training on our editing labels (634 pairs)
  carries nothing over: 54% (49% to 61%) of held-out eval-task editing
  pairs, where a writer that had learned their signal as well would get
  about 65%. So the noise is not what stops training; our labels have no
  direction in common across tasks. Its full eval run is going.

## The five methods

| Method | Status | Changes done before first failure (of 3) | First change works | Whole sequence works | Samples passing initial tests |
|---|---|---:|---:|---:|---:|
| Original writer | done | 1.43 | 67% | 26% | 58% |
| Maintainability prompt | done | 1.43 | 70% | 25% | 60% |
| Ours (DPO on editing outcomes, dpo3) | done | 1.45 | 71% | 25% | 64% |
| Static ranking (DPO on Radon MI) | done | 1.35 | 67% | 23% | 50% |
| Correctness-only (fine-tuning on passing programs) | done | 1.47 | 72% | 25% | 66% |

All rows use the same 16 eval tasks, the same frozen editor
(Qwen2.5-Coder-14B), budget and selection. The selection is the writer's
passing programs, at most 8 per task in sample order, each given 2 change
sequences × 3 repetitions. Differences from the original writer, from a
paired bootstrap over the 16 tasks:

| Method | Changes done before first failure | First change works | Whole sequence works | Samples passing initial tests |
|---|---|---|---|---|
| Maintainability prompt | +0.00 (−0.10 to +0.10) | +3 pts (−1 to +8) | −1 pt (−5 to +4) | +2 pts (−3 to +8) |
| Ours (dpo3) | +0.02 (−0.11 to +0.19) | +4 pts (+0 to +9) | −1 pt (−6 to +5) | +6 pts (+2 to +12) |
| Static ranking | −0.08 (−0.23 to +0.08) | +0 pts (−6 to +8) | −3 pts (−8 to +1) | −8 pts (−18 to +1) |
| Correctness-only | +0.05 (−0.09 to +0.22) | +5 pts (+1 to +10) | −1 pt (−7 to +6) | +8 pts (+1 to +15) |

![Each method's difference from the original writer in changes done before the first failure and in samples passing the initial tests, with 95% intervals (trained writers: seed 42), and the estimates of training seeds 2 and 3 as open marks](../harness/results/figures/methods.png)

Against ours (dpo3), same measures in the same order:

| Method | Changes done before first failure | First change works | Whole sequence works | Samples passing initial tests |
|---|---|---|---|---|
| Static ranking minus ours | −0.10 (−0.35 to +0.11) | −4 pts (−11 to +3) | −3 pts (−10 to +3) | −14 pts (−24 to −5) |
| Correctness-only minus ours | +0.03 (−0.05 to +0.10) | +1 pt (−2 to +4) | −0 pts (−2 to +2) | +2 pts (−5 to +8) |

Pages: [original writer](../harness/results/base_writer_eval.md),
[maintainability prompt](../harness/results/maintainability_prompt_eval.md),
[ours](../harness/results/dpo3_eval.md),
[static ranking](../harness/results/radon_eval.md),
[correctness-only](../harness/results/sft_eval.md).

## The two trained baselines, in plain words

Both ran on the RTX 5070 machine, one after the other: static ranking from
2026-11-10 05:00 to 2026-11-11 03:54 PST (run 20261110T134603Z-31b2e3),
correctness-only from 2026-11-11 03:55 to 2026-11-12 03:34 PST (run
20261111T122905Z-5cae35). Nothing is running now.

A baseline is a simpler alternative that our method is compared against,
to see whether learning from real editing results is worth its cost. Both
of these were planned in the proposal from the start. They are part of the
five-method comparison, not new attempts after the first results.

**1. Static-ranking baseline (Radon)**

- **The idea:** instead of watching an editor change the code, a fixed
  formula judges which program is "more maintainable". Radon is a standard
  tool that scores code from things like length and complexity.
- **How it was trained:** exactly like dpo3, with the same 28 tasks, the
  same number of pairs (160), the same training settings and the same
  conversion. The only difference is who decided which program in each
  pair was better: the formula instead of the editor. If it does as well
  as dpo3, a cheap formula could replace our expensive editing step.
- **The terms used for it:**
  - `configs/rtx5070_eval_radon.yaml` is the settings file for this run.
  - `20261110T134603Z-31b2e3` is the run's ID: its start time plus a
    random tag. It is how its results are found in the database later.
  - "Loss 0.54 at the last step (dpo3: 0.55)" is a training progress
    number. The two being so close means both trainings went about
    equally far, which keeps the comparison fair.
  - "Passed the same export checks" means it was converted for Ollama the
    same verified way as dpo3, so the conversion did not change anything
    by accident.
- **The result (finished 2026-11-11):** it did no better than the original
  writer. The editor got 1.35 changes done before its first failure,
  against 1.43 (difference −0.08, interval −0.23 to +0.08), and fewer of
  its programs passed the initial tests (50% against 58%). Its programs
  score only slightly higher on the formula itself (43.5 against 42.6 out
  of 100), about as much as just asking for maintainable code. Against
  dpo3 the main measure cannot be told apart either (−0.10, interval −0.35
  to +0.11). Because neither trained writer beat the original, this
  comparison cannot yet say whether real editing results are a better
  training signal than the formula. Its pass rate is 14 points below
  dpo3's, although both were trained on pairs of working programs.
  Together with the correctness-only result below, this suggests the
  formula's preferences work against the pass rate, while training on the
  writer's own working programs lifts it.

**2. Correctness-only baseline**

- **The idea:** no preferences at all. The writer is simply trained on its
  own programs that worked, 201 of them from the same 28 tasks.
- **Why it matters:** dpo3's one clear effect was writing working programs
  more often (64% vs 58%). This baseline tests whether that comes from our
  method or just from extra training on correct code. If this one gets the
  same boost, the boost is not special to our method.
- **The steps:** 16 minutes of training, about 15 minutes converting the
  model ("export", with the same checks as dpo3), then 23 hours on the
  eval tasks.
- **The result (finished 2026-11-12):** it got the same boost. 66% of its
  programs pass the initial tests, against 58% for the original (interval
  +1 to +15 points) and 64% for dpo3. On every measure it is as good as
  dpo3: 1.47 changes done before the first failure against dpo3's 1.45
  (difference +0.03, interval −0.05 to +0.10), and the first change works
  72% of the time against 71%. So the boost is not special to our method,
  and the preferences in our 160 pairs (which program the editor found
  easier to change) made no difference we can measure. Its programs are a
  little less varied: 234 different programs among 256 samples, against
  252 for the original and dpo3.

## The comment test, in plain words

- **The worry:** a writer could "win" without writing better-organized
  code, by leaving comments that tell the editor what to do. The proposal
  plans this check: rerun the evaluation with all comments removed before
  the editor sees the code. If a method's results drop, its advantage came
  from the comments.
- **How it ran:** all five methods, on the same programs, from 2026-11-12
  03:47 to 2026-11-13 07:16 PST (27.5 hours). Most programs have no
  comments at all. The editor sees exactly the same thing for those as in
  the normal run, so their results were reused from the store instead of
  asking the editor again (all 2,904 of these trials came out identical,
  as they should). Only the 52 programs with comments needed new editing.
  That made it about a day instead of five.
- **The result (finished 2026-11-13):** nothing changes.

  | Method | Programs with comments | Changes done before first failure, normal → no comments |
  |---|---:|---:|
  | Original writer | 4 of 110 | 1.43 → 1.41 |
  | Maintainability prompt | 32 of 108 | 1.43 → 1.44 |
  | Ours (dpo3) | 5 of 113 | 1.45 → 1.45 |
  | Static ranking | 8 of 94 | 1.35 → 1.35 |
  | Correctness-only | 3 of 111 | 1.47 → 1.48 |

  Only the maintainability prompt makes the writer comment much (a third
  of its programs), and the editor does just as well without those
  comments. Our writer comments as rarely as the original, so it did not
  learn to leave hints. Page:
  [comment ablation](../harness/results/nocomments_eval.md).

## Why nothing shows up, in plain words

Four checks on the results we already have (2026-11-13), to find out
whether the problem is the test, the training signal or the training:

- **Is there room to improve at all?** For each task, take the program
  that did best on one list of changes and see how it does on the other
  list. On the train tasks it does no better than average (+0.03 changes).
  On the eval tasks it does somewhat better (+0.15 to +0.27), but a writer
  that only leans towards its better programs would gain under 0.1, less
  than this eval can detect.
- **Do winners stay winners?** If program A beats program B on one list of
  changes, does it also beat B on the other? Only 58% of the time, close
  to a coin flip. Even two runs of the same list agree only 60% of the
  time.
- **Did our writer learn anything that carries over?** On pairs it never
  saw, it prefers the winner 55% of the time (63% on eval tasks, 36% on
  dev tasks), against 97% on the pairs it was trained on. It mostly
  memorized its training pairs.
- **What do winners look like?** No code feature (length, number of
  functions, complexity, Radon score, comments, ...) tells winners from
  losers consistently, and our writer's code did not change on any of
  them. The Radon writer's code did change, on exactly the features its
  formula rewards, so training works when the labels are consistent.

**The reason:** the editor is random enough (temperature 0.7) that the
same program, given the same changes, often succeeds once and fails the
next time. 95% of the differences in score within a task come from this,
and 4% from the program. The programs are about 47 lines long, nearly all
built the same way (the task fixes the methods), and the editor rewrites
whole files, so how a program is organized barely matters to it.

**Is it just the editor's temperature?** No. We reran the dev tasks with
the editor at temperature 0.2. It got the same results and repeated
itself a little more on the same changes, but a program that did well on
one set of changes still did no better on the other. Only 1% of the
differences came from the program. Most of the luck stayed.

**Is it because the editor rewrites whole files?** We can't tell yet. We
made the editor send small search-and-replace edits instead, so it has to
work within the existing code. The editor model is bad at this: it sends
too many edits at once, gets cut off, or tries to edit code that isn't
there yet. It finished both changes 25% of the time instead of 53%. Again
only 1% of the differences came from the program, but with this many
format mistakes the run can't tell whether a better patching editor would
help.

**What it means:** more seeds or other training settings cannot help. The
tasks need to make the program matter: bigger programs with room for
different designs, changes that cut across the design, an editor that
works within the existing code (which needs a stronger editor or a
simpler edit format than search-and-replace), and a check with these
diagnostics on a few pilot tasks before more training. Page:
[diagnostics](../harness/results/diagnostics.md).

## What was done

### Tasks (2026-10-21 to 2026-11-05)

- Added the 60 task families: 8 dev (2 new plus the 6 that existed), 36
  train and 16 eval. `harness/tasks/FAMILIES.md` documents each family and
  every change below.
- **Writer check:** a task is usable only if enough of the writer's samples
  pass its initial tests, and many first failed it. Two kinds of fix, applied
  the same way everywhere:
  - Input checks the writer skips anyway were made unspecified (True as a
    number, non-string names other than `""` and `None`, which error comes
    first). Their hidden tests went with them.
  - Behaviour the writer kept getting wrong was stated more plainly, with
    examples.
- **Redesigns:** some tasks were redesigned to fit what the writer does
  anyway: robot_fleet, hangman_games, ticket_desk, iou_tracker and
  pantry_inventory (three times each for the last two), 8 of the eval
  tasks, and library_catalog. All 60 tasks now pass the writer check.
- **Change tests:** these were brought in line with the same rules. Then
  the checks were rerun on the final program of every failed editing step.
  Where nearly every failure missed a rule that the change request states
  but no public check covered, a small public check was added (15 in eval
  tasks, 11 in train tasks, and some in dev tasks). Each new check passes
  every step that succeeded before. Changes that are only hard were left
  alone.

### Settings (2026-10-26 to 2026-11-01)

All are listed under "Changes from the proposal" in the README. The main
ones:

- **Hardware:** everything runs on an RTX 5070 (12 GB), not the RTX 5090.
  The writer (Qwen2.5-Coder-7B) and the editor (Qwen2.5-Coder-14B) are both
  4-bit in Ollama, with an 8192-token context.
- **Programs edited per task:** 16 writer samples per task, of which the
  first 8 distinct passing programs are edited. With 8 samples, too few
  programs passed to reach 100–300 pairs.
- **Pairing:** `all_pairs`, at most 8 pairs per task. A pair needs the
  chosen program to complete at least 2 more changes than the rejected one,
  summed over sequences and repetitions (`min_step_gap: 2`).
- **Scoring:** a program scores changes completed in a row, with no partial
  credit, and the editor gets 8 turns. Writer temperature is 0.4.
- **Dev calibration:** 53 pairs from 130 comparisons, a tie rate of 0.23,
  repetition agreement of 0.84 and 47 seconds per editing step.
- **Infrastructure:** program files are now flushed to disk before they are
  recorded, after two WSL crashes left empty files. The README explains how
  to run under WSL on Windows without those crashes.

### Training data (train collection)

- 36 train tasks × 16 samples = 576 writer programs. 256 were edited, 177
  failed the initial tests, 46 were duplicates and 97 were over the
  8-program cap.
- 2,679 editing steps gave 821 comparisons and 229 pairs from 31 tasks (tie
  rate 0.19, repetition agreement 0.84).
- Filtering (`scripts/filter_pairs.py`) gives the training file:
  - pairs whose chosen program wins in at least 2 of the 3 repetitions:
    182;
  - minus cosmetic pairs, whose two programs are the same code apart from
    strings, docstrings, local names and annotations: **160 pairs from 28
    tasks**.

### DPO training (2026-11-08)

- `harness/src/harness/train_dpo.py` now runs its own DPO loop. TRL's
  trainer ran out of memory at 12 GB, because it computes the whole
  vocabulary's scores at every position.
- Setup: QLoRA (4-bit NF4), LoRA rank 16 on every linear layer, beta 0.1,
  2 epochs, 8 pairs per step. A run takes about 25 minutes and peaks at
  8.3 GB.

### Serving the trained writer exactly like the original (2026-11-08)

Ollama cannot load LoRA adapters, and the original writer is the official
Q4_K_M file. So the adapter is merged into the weights
(`scripts/merge_lora.py`) and converted with llama.cpp:

- conversion goes through f16 (the official file was made from f16);
- quantization reuses the official file's per-tensor types
  (`scripts/gguf_quant_types.py`);
- metadata the official file does not have is dropped.

**Check:** the untrained model sent through this route reproduces the
official file byte for byte. A trained writer's 143 tensors that LoRA does
not touch are identical to the official ones, and all 196 trained ones
differ. So any difference in results comes from training, not from
conversion. README, "Serving the trained writer".

### Choosing the training settings on the dev tasks (2026-11-08 to 11-09)

Only the learning rate was varied; the eval tasks were not touched.

| | Original | dpo2 (lr 5e-5) | dpo3 (lr 2e-5) |
|---|---:|---:|---:|
| Changes done before first failure (of 2) | 1.25 | 1.21 | 1.29 |
| First change works | 72% | 70% | 74% |
| Whole sequence works | 53% | 52% | 55% |
| Distinct programs among 128 samples | 113 | 101 | 114 |

- **lr 5e-6:** barely trained. The loss stayed at 0.68 after 2 epochs.
- **dpo2, lr 5e-5:** over-optimized. Training loss fell to 0.21, and the
  writer repeated itself: course_enrollment's 15 passing samples were only
  4 different programs, and library_catalog passed 1 of 16.
- **dpo3, lr 2e-5:** kept the original's variety and was slightly ahead
  (+0.04, interval −0.07 to +0.14), so it went to the eval tasks.

Pages: [dpo2](../harness/results/dpo2_dev.md),
[dpo3](../harness/results/dpo3_dev.md),
[original](../harness/results/base_writer_dev.md).

### The two trained baselines (2026-11-10 to 11-12)

Both see the same 28 train tasks and use dpo3's training settings, so only
the training signal differs:

- **Static ranking:** prefers the program with the higher Radon
  Maintainability Index. `scripts/static_ranking.py` gives 271 pairs, and
  `scripts/match_pairs.py` keeps as many per task as ours has (160).
  - 33 of the 160 are pairs of ours with the same winner;
  - 22 are pairs of ours with the opposite winner;
  - 105 are pairs ours does not have.

  Its training fit the formula's preferences more easily than ours fit
  the editing ones: by the second epoch, mean loss 0.55 against 0.61 and
  reward accuracy 99% against 96%.
- **Correctness-only:** supervised fine-tuning
  (`harness/src/harness/train_sft.py`) on the 201 passing programs these
  tasks' pairs were built from (`scripts/sft_programs.py`). It sees the same
  programs as our writer but not which were easier to change. 51 steps in
  16 minutes; the loss per program token fell from 0.051 to 0.019.

### Comment ablation (2026-11-12 to 11-13)

- One config per writer (`configs/rtx5070_eval*_nocomments.yaml`): the
  normal eval config plus `editor.view_transform: strip_comments`, which
  removes every comment and docstring before a sequence's first step.
- Programs with nothing to strip give the editor the same prompt with the
  same seed, so their trials replay from the stored replies. All 2,904 of
  them match the normal run step for step (status and output program;
  `scripts/ablation_compare.py`). The five runs needed 1,980 new editor
  calls, about a tenth of the five normal runs' 20,078.
- One trial hit a Docker error and was retried by rerunning its config.

### Diagnostics (2026-11-13)

- `scripts/diagnostics.py`: headroom (best program by one sequence, scored
  on the other), how often winners agree across sequences and repetitions,
  and a variance decomposition of trial scores (program, program ×
  sequence, trial), also for other measures of the first change.
- `scripts/implicit_reward.py`: DPO's implicit reward of the four adapters
  on the training pairs and on the base writer's dev-task and eval-task
  pairs (forward passes, 2.5 hours on the GPU).
- `scripts/winner_features.py`: 23 static features, their within-task
  correlation with the editing score, a leave-one-task-out pair
  classifier, and how far each trained writer's programs moved on them.
- Fixed: a resample in which no pair was decided on both sides gave an
  undefined share that broke the sort of the bootstrap. Every interval
  in the diagnostics page is unchanged; only the small dev-task runs drew
  such resamples.

### Editor-temperature probe (2026-11-13)

- `configs/rtx5070_pc_editor_t02.yaml`: the 8 dev tasks' programs edited
  again with the editor at temperature 0.2 instead of 0.7. Run
  20261114T014031Z-9433c1: 343 steps, 1,059 editor calls, 0 infrastructure
  errors, about 6.5 hours (paused for 3 hours on request).
- Same results on the changes (−0.03, −0.14 to +0.06). Two repetitions of
  the same sequence pick the same winner more often (68% against 50%), but
  winners on one sequence are a coin flip on the other (49%), the program
  share falls from 4% to 1% (0% to 16%), and the held-out headroom from
  +0.12 to −0.00.

### Patch-editor probe (2026-11-13 to 11-14)

- `editor.edit_format: search_replace` (`models/patch.py`,
  `prompts/editor_patch_v1.md`): the editor sends SEARCH/REPLACE edits of
  the current files instead of whole files. Off by default; the editor key
  of every existing config is unchanged.
- The format went through three versions on one dev task: edits applied
  one by one instead of all or nothing, a message for edits that quote
  code not yet in the file, and a worked example in the prompt.
- `configs/rtx5070_pc_editor_patch.yaml`: the same 51 dev-task programs.
  Run 20261114T075822Z-4da442: 482 steps, 1,889 editor calls, 0
  infrastructure errors, about 10 hours.
- Much worse on the changes: the whole sequence works 25% of the time
  against 53% (−43 to −13 points). Per step, 3.9 editor calls against 2.2,
  out of turns 22% against 10%, and 6% of replies cut off at the length
  limit (none for whole files). Program share 1% (0% to 16%), winners on
  one sequence win on the other 48% of the time, held-out headroom +0.05
  (−0.22 to +0.32).

### Design-sensitive pilot (2026-11-14)

- Three new dev tasks (`tasks/fuel_depot`, `tasks/herd_paddocks`,
  `tasks/sample_freezers`): primitives plus composite operations that move
  everything from one place to another, whose construction the spec leaves
  open, and changes that cut across every operation (a capacity or
  allowed-species rule, a flag that blocks every move, undo).
  `configs/rtx5070_pilot.yaml` and `configs/rtx5070_pilot_maintain.yaml`
  (the plain and the maintainability prompt).
- The first version passed 0 of 96 writer samples because of spec traps
  unrelated to design (re-adding removed ids, the order of `KeyError` and
  `ValueError`, type checks, an inconsistent parameter name, the order of
  moved items). After fixing them, 25 of 96 passed.
- Editing them failed the gate: 5 of 137 steps work, program share 0%,
  held-out headroom +0.00. The failing hidden tests are again edge rules
  (zero-sized moves, error order). Re-graded without those, the capacity
  and allowed-species changes work in about 85% of trials for programs
  built either way, and undo fails for every program.
- `scripts/diagnostics.py` no longer crashes when no task's scores vary.

### Editor-size probe (2026-11-14 to 11-15)

- `configs/rtx5070_pc_editor_7b.yaml` and `configs/rtx5070_pc_editor_3b.yaml`:
  the same 51 dev-task programs edited by Qwen2.5-Coder-7B (run
  20261115T040402Z-94b9a5, 428 steps, about 5 hours) and Qwen2.5-Coder-3B
  (run 20261115T091404Z-24e38f, 316 steps, about 3 hours).
- 7B: first change works 40% (14B: 72%); program share 7% (0% to 19%),
  program × sequence 7%, held-out headroom +0.03 (−0.10 to +0.16).
- 3B: first change works 3%; 284 of 316 steps run out of turns.

### Design probe (2026-11-15)

- `scripts/design_probe.py` takes hand-written programs for a task through
  its change sequences with the editor, in a store of its own. The programs
  and every trial are in `harness/results/design_probe/`: a `state` and a
  `log` program each for sample_freezers and herd_paddocks.
- Prompt v2, both sequences, 6 reps: the `log` program passes undo in 1 of
  6 on each task and the `state` program in 0. Of the editor's 77 undo
  methods for the `log` programs, 35 keep a stack of their own, 42 use the
  log but add inverse operations or copies, and none just drops the last
  entry and rebuilds.
- `prompts/editor_v3.md` (`configs/rtx5070_pilot_editor_v3.yaml`) adds one
  paragraph: build the change on the program's existing design rather than
  next to it, and keep it as small as that design allows. Undo first
  (sequence s2), 6 reps: herd_paddocks `log` 4 of 6, `state` 0 of 6
  (one-sided Fisher p = 0.03); 10 of its 31 undo methods for the `log`
  program are the two-line version. sample_freezers: 0 and 0. The editor
  breaks existing behavior for both programs and runs out of turns.
- `configs/rtx5070_pc_editor_v3.yaml`: prompt v3 on the 51 dev-task
  programs (run 20261115T145931Z-d53335, 516 steps, about 6 hours). First
  change works 69% (v2: 72%); program share 7% (4% to 10%; v2: 4%);
  winner on A also wins on B 75% (64% to 86%; v2: 59%); held-out headroom
  +0.13 (+0.05 to +0.21; v2: +0.12).
- `writer.design_hints` (`config.py`, `collection/collect.py`): sample i is
  sent the writer prompt with hint i mod the number of hints added as a
  "Design" section, while candidates and pairs keep the plain prompt.
  `scripts/hint_summary.py` reports how each hint's programs fare against
  their task's average. `configs/rtx5070_pc_hints.yaml` is the dev probe
  with 8 hints and prompt v3 (run 20261115T211638Z-3f73df, 335 steps, about
  5 hours): 52 of 124 distinct programs pass the initial checks (3 to 8 of
  16 samples per hint, 11 without one), 44 edited. First change works 74%;
  program share 2% (0% to 7%); winner on A also wins on B 53% (36% to 69%);
  held-out headroom +0.02 (−0.16 to +0.16). Against the task mean, the
  best hints are a class per kind of thing (+0.24, +0.00 to +0.69, 3
  programs) and rules as data (+0.09, −0.11 to +0.39).
- `scripts/edit_carryover.py`: whether the lines changed, tokens written
  and existing functions modified by successful steps carry over between
  sequences. On the train tasks the program with the smallest edits on one
  sequence is at −0.005 log lines (−0.025 to +0.015), −0.055 log tokens
  (−0.114 to +0.004) and −0.06 functions (−0.12 to +0.01) on the other;
  the dev configs are alike (`harness/results/diagnostics.md`).
- Programs with a public method that changes data and calls another (what
  breaks a snapshot-per-method undo): 13 of 353 train programs, all
  robot_fleet; none of the dev programs. So a general undo change was not
  built.

### Outline editor (2026-11-15)

- `editor.edit_format: functions` (`models/outline.py`,
  `prompts/editor_outline.md`, `collection/editor.py`): the program is
  shown as an outline with function bodies hidden; `SHOW <names>` opens
  them; complete functions, methods and classes are spliced in by name. A
  def that would replace a hidden one not opened in an earlier turn, or
  whose body is only `...`, is skipped with a message; SHOW lines count
  inside code blocks too. Whole-file and SEARCH/REPLACE keys are unchanged;
  the format adds its own protocol version to the editor key.
- Smoke tests on bank_ledger: without the opened-first rule the editor
  rewrote whole classes from the outline and ran out of turns; with it, 7
  of 8 steps work (2 programs × 2 sequences), at 6.5 calls per step.
- `configs/rtx5070_pc_outline.yaml`: the dev probe on the hints run's
  programs, 10 turns per step (run 20261116T031616Z-73eee1, 440 steps,
  2,650 editor calls, about 10 hours, 0 infrastructure errors). Against
  the whole-file editor on the same programs: 0.94 changes per sequence
  against 1.23 (−0.29, −0.49 to −0.10), whole sequence 32% against 51%;
  program share 0% (0% to 4%), program × sequence 14%, winners agree
  across sequences 49%, held-out headroom −0.01 (−0.14 to +0.10). Fails
  the gate, so `configs/rtx5070_train_outline.yaml` and
  `configs/rtx5070_eval_outline.yaml` (drafted for a rerun) were not run.

### Readability control (2026-11-16)

- `editor.view_transform: obscure` (`collection/view.py`): before a
  sequence's first step, comments, docstrings and blank lines go, and
  private names, data attributes (names only ever set as `self.x = ...`)
  and local variables are renamed to `_x1`, `a1`, `v1`. Public functions,
  classes and methods, parameters, keywords, imports, class attributes and
  attribute names of builtin types stay. Tests: a program behaves the same
  before and after, and every task's reference and planted-bug programs
  keep their public interface.
- `scripts/obscure_check.py`: all 51 of the first dev run's programs pass
  their initial tests once obscured (on average 0.4 private names, 1.7
  data attributes and 0.8 local variables renamed per program).
- `configs/rtx5070_pc_obscure.yaml`: the same programs, editor and seeds as
  `rtx5070_pc.yaml`, with the obscured view (run 20261116T133752Z-e9bd81,
  306 trials, 536 steps, 1,134 editor calls, 6 hours 20 minutes, 0
  infrastructure errors). On average 7% of each program's bytes go. The
  dev tasks' change tests read no data attribute, so the renaming cannot
  fail them by itself. Against the readable programs: 1.21 changes per
  sequence against 1.25 (−0.04, −0.17 to +0.07; the same trial by trial,
  `scripts/ablation_compare.py`), first change 73% against 72%, whole
  sequence 47% against 53% (−6 points, −11 to −2, mostly bank_ledger and
  parking_garage); program share 0% (0% to 5%), held-out headroom +0.05
  (−0.01 to +0.14).
- `configs/rtx5070_pc_writer_3b.yaml`: the dev run with Qwen2.5-Coder-3B
  as the writer (run 20261116T195823Z-de1d3b, 128 samples, 118 steps, 1
  hour 24 minutes, 1 infrastructure error). 10 of 120 distinct programs
  pass the initial tests (shopping_cart 8, course_enrollment 1,
  team_roster 1, the other five tasks 0), and 7 replies did not parse. The
  failures are real mistakes (lists never created, checks in a different
  order from the spec's). Only shopping_cart has two or more passing
  programs, and they all score the same: 0 pairs. Fails the gate, so the
  3B rerun was not started.
- `configs/rtx5070_pc_editor_7b_obscure.yaml`: the readability control
  with the 7B editor, paired trial by trial with
  `rtx5070_pc_editor_7b.yaml` (run 20261116T212312Z-963d55, 306 trials,
  435 steps, 1,819 editor calls, 5 hours 32 minutes, 0 infrastructure
  errors). 0.53 changes per sequence against 0.50 (+0.03, −0.06 to +0.12;
  the same trial by trial), first change 41% against 38%, whole sequence
  12% against 11%; program share 0% (0% to 1%), winners agree across
  sequences 36%, held-out headroom −0.06 (−0.14 to −0.01).
- `scripts/step_effects.py`: each first change on its own, with each
  program's working repetitions and a one-way program share. Train: of 72
  first changes, 20 have no variance (18 every program passes, 2 none
  does), 23 a share of 0, 20 below 25%, 9 of 25% or more (3 of 50% or
  more); dev 6, 4, 4, 2 of 16; eval 4, 16, 6, 6 of 32.
- `scripts/flip_pairs.py`: the label-noise control. 24, 48 and 80 of the
  160 matched Radon pairs swapped (seed 20261116), each trained with
  dpo3's settings (`/home/pc/models/dpo/radon_f15`, `radon_f30`,
  `radon_f50`; final loss 0.59, 0.67, 0.67, against 0.54 for radon and
  0.55 for dpo3). Held-out Radon pairs from `scripts/static_ranking.py` on
  the base writer's dev (60) and eval (114) programs. Implicit reward on
  the eval-task pairs (`scripts/implicit_reward.py`): radon 79% (67% to
  89%), radon_f15 75% (61% to 86%), radon_f30 56% (39% to 73%), radon_f50
  40% (26% to 55%), dpo3 46%, sft 46%. The dev-task pairs (8 tasks) cannot
  tell them apart (57% to 68%, intervals about 40 points wide).
- `configs/rtx5070_eval_radon_f15.yaml`, `_f30`, `_f50`: the three noisy
  writers, served like the others, sampled on the 16 eval tasks with
  `--until initial` (runs 20261117T054842Z-813093, 20261117T064853Z-e6acef,
  20261117T074816Z-271d39; 256 samples each, 0 infrastructure errors).
  `scripts/winner_features.py`: Radon MI of passing programs +0.39 (+0.07
  to +0.83), +0.06 (−0.08 to +0.20), +0.14 (−0.09 to +0.52) base SDs;
  radon +0.43. Initial pass 57%, 65%, 60% (base 58%, radon 50%).
- `scripts/static_ranking.py --score-noise R` and `--no-cap`: rank by MI
  standardized within each task times √R plus Gaussian noise times
  √(1 − R), per program; pairs record both programs' MI. R = 0.18 (seeds
  20261116 and 2), 0.47 and 0.80, matched to dpo3's 160 pairs (119, 125,
  143 and 159 of them prefer the higher-MI program), and 0.18 uncapped
  (627 pairs, 433), each trained with dpo3's settings
  (`/home/pc/models/dpo/radon_rel18`, `radon_rel18s2`, `radon_rel47`,
  `radon_rel80`, `radon_rel18_all`; final loss 0.55, 0.55, 0.54, 0.52,
  0.59; 2026-11-17 00:33 to 04:21 PST). Implicit reward on the eval-task
  Radon pairs (`runs/rtx5070_pc/dpo/implicit_reward_scorenoise.jsonl`):
  58% (42% to 73%), 71% (54% to 86%), 74% (57% to 87%), 81% (68% to 92%),
  81% (66% to 92%); radon 79%, radon_f30 56%. Dev-task pairs 47% to 68%,
  no separation.
- `scripts/diagnostics.py` no longer fails when every trial of a measure
  gets the same score.

### All-pairs editing writer (2026-11-17)

- Scorer rule `aggregate` (`collection/scorer.py`): the higher mean score
  over sequences wins even if one sequence disagrees, so each program has
  one score and a task's pairs never contradict each other.
  `configs/rtx5070_train_aggregate.yaml` (rule `aggregate`, no per-task
  cap, min step gap 1) rebuilds the train collection's pairs from the
  store: 634 pairs from 36 tasks, against 627 for the control's all-pairs
  writer. `configs/rtx5070_dev_aggregate.yaml` and
  `rtx5070_eval_aggregate.yaml` give the base writer's held-out editing
  pairs paired the same way (98 from 7 dev tasks, 298 from 16 eval tasks).
- `/home/pc/run_dpoall.sh`: dpo_all trained on the 634 pairs (none too
  long) with dpo3's settings (`/home/pc/models/dpo/dpo_all`, 159 steps,
  final loss 0.33, reward margin +1.11; 05:02 to 06:37 PST). Implicit
  reward of dpo3, dpo_all, radon and radon_rel18_all on those held-out
  pairs and the Radon eval pairs
  (`runs/rtx5070_pc/dpo/implicit_reward_dpoall.jsonl`, 07:47): dpo_all
  54% (49% to 61%) eval, 47% (29% to 66%) dev, 47% Radon; base model
  log-probability 56%, 57%; dpo3 52%, 37%.
- `scripts/noise_ceiling.py`: what a writer that learned a signal would
  score on held-out labels this noisy. radon_rel18_all over every pair of
  the 106 Radon eval programs: 71% against MI, 65% (58% to 71%) against MI
  plus per-program noise at reliability 0.42, 60% (51% to 67%) at 0.18.
- dpo_all exported as writer-dpo_all-ctx8k and run through the full eval
  collection (`configs/rtx5070_eval_dpo_all.yaml`): run
  20261117T160216Z-85a677, stopped at 11 of 16 tasks on 11-17 19:39 for
  the history suite, resumed as 20261119T160709Z-54f9b9 (08:07 to 12:43
  on 11-19). 979 editing steps, no infrastructure errors. No sample passes
  the initial checks on rover_fleet or task_board, so 14 paired tasks:
  against the base writer −0.00 changes before the first failure (−0.11
  to +0.12), first change +4 pts (−1 to +8), pass rate −13 pts (−26 to
  +0); against dpo3 −0.03 (−0.19 to +0.09), pass rate −20 pts (−32 to
  −8).
- radon_rel18_all exported and sampled on the eval tasks
  (`configs/rtx5070_eval_radon_rel18_all.yaml`, `--until initial`, run
  20261119T210109Z-858d35, 13:01 to 13:49), then
  `scripts/winner_features.py` (`/home/pc/dpoall_shifts.md`). Its passing
  programs score +0.58 base standard deviations higher on MI (+0.16 to
  +1.11; the clean radon writer +0.43, +0.04 to +0.88), and are shorter
  (−1.11 SD lines of code, −1.11 SD duplicated lines). But only 80 of its distinct programs pass the initial checks,
  none on 7 of the 16 tasks. dpo_all's passing programs mainly gain
  docstrings (+3.65 SD, +1.64 to +5.85), which don't go with higher
  editing scores (within-task correlation −0.16).

### History suite and the DPO+NLL writer (2026-11-17 to 11-19)

Every decision is recorded in `harness/tasks/HISTORY_SUITE.md`, and the
results are in `harness/results/hist2_eval.md`.

- **The tasks.** There are 30 families (16 train, 4 dev, 10 eval) with
  composite operations, getters that expose insertion order, and undo in
  every sequence. The editor uses `editor_v3` (build on the program's
  design).
- **First gate.** On the first three train tasks of the first collection
  (prose hints, 8 turns, 2 reps), undo worked in 1 of 92 trials and the
  program share was 0%. That collection was stopped.
- **Design probe** (`results/design_probe/hist_cargo_holds/`). Undo as the
  first change worked in 2 of 3 trials for a deep-copy-of-state program
  and 0 of 3 for the in-place one. The writer ignored that design in prose
  (2 of 35) and as a code fragment (1 of 24). It followed a whole example
  class for an unrelated spec in every hinted sample.
- **Train collection** (`configs/rtx5070_hist_train_hints2.yaml`). The
  example goes to 3/4 of 16 samples, with 5 turns and 1 rep. Run
  20261118T121402Z-52abf4 took 04:14 to 09:15 PST. 84 programs passed,
  38 of them copy designs. Against their task's mean, copy designs score
  +0.16 (+0.08 to +0.26) and the others −0.13. The aggregate rule
  (`rtx5070_hist2_train_aggregate.yaml`) gives 83 pairs, 74 of them
  preferring a copy design (`runs/rtx5070_pc/dpo/hist2_dpo.jsonl`).
- **Plain DPO** (`hist2_dpo`, dpo3's settings): on dev, 0 of 21 passing
  programs used the copy design. It was stopped before any eval trial.
- **`train_dpo.py --nll-weight`** adds the chosen program's per-token NLL;
  the log now also shows the chosen and rejected log-probability shifts.
  Dev results, with lr and epochs:

  | Setting | lr, epochs | Copy-design programs of passing (base 0 of 30) | Chosen shift | Rejected shift |
  |---|---|---|---:|---:|
  | A (`hist2_rpo`) | 2e-5, 2 | 0 of 27 | +16 | +1 |
  | B (`hist2_rpo_b`) | 5e-5, 3 | 4 of 7 | +51 | −14 |
  | C (`hist2_rpo_c`) | 5e-5, 2 | 11 of 18 | +40 | −2 |
  | D (`hist2_rpo_d`) | 3e-5, 3 | 10 of 20 | +36 | −7 |

  B's eval was stopped during its first task's writer sampling, before
  any editing. The rule fixed before C and D were trained (at least two
  thirds of base's passing programs, then the most copy designs) chose D.
  Scripts: `/home/pc/run_hist2_rpo.sh`, `run_hist2_rpo2.sh`.
- **Eval** (9 paired tasks). Runs: D 20261118T220928Z-4bf8af (14:09 to
  17:39), base 20261119T013930Z-90962e (to 21:48), control `hist2_sft`
  20261119T063506Z-842b2f (to 02:41 on 11-19).

  | Comparison | Changes before first failure | First change works | Samples passing initial checks |
  |---|---|---|---|
  | D − base | +0.24 (+0.10 to +0.39) | +10 pts (+5 to +15) | −22 pts (−38 to −5) |
  | D − control | +0.22 (+0.07 to +0.40) | +10 pts (+2 to +19) | −11 pts (−24 to +1) |
  | Control − base | +0.02 (−0.03 to +0.06) | −1 pt | −11 pts |

  The control is SFT on the 83 passing programs with D's lr and epochs.
  Counting failing samples as 0 (after the fact): base 0.17, control 0.16,
  D 0.23 changes per sample.
- **Second seed** of D (`hist2_rpo_d_s43`, seed 43, same pairs and
  settings, `/home/pc/run_hist2_seed.sh`): trained from 02:42 on 11-19,
  eval run 20261119T114314Z-8ac0c3 to 08:06, 205 steps, no infrastructure
  errors. On the dev tasks, 11 of its 15 passing programs used the copy
  design. Same 9 tasks:

  | Comparison | Changes before first failure | First change works | Samples passing initial checks |
  |---|---|---|---|
  | Seed 43 − base | +0.43 (+0.20 to +0.66) | +15 pts (+7 to +24) | −11 pts (−28 to +7) |
  | Seed 43 − control | +0.41 (+0.18 to +0.66) | +16 pts (+7 to +26) | +0 pts (−13 to +12) |
  | Seed 43 − seed 42 | +0.18 (+0.04 to +0.32) | +6 pts (−2 to +12) | +11 pts (+5 to +17) |

  With recipe_binder (one passing sample per writer), the planned 10-task
  comparison against base gives +0.53 (+0.26 to +0.83). Per sample
  (after the fact): 0.37, against base +0.19 (+0.05 to +0.36).
- **Next:** dpo_all's eval resumed at 08:07 on 11-19 and finished at 12:43
  (`run_dpoall_resume.sh`; null, see finding 26). Then radon_rel18_all's
  eval-task code. Seeds 2 and 3 of dpo3, sft and radon (`run_seeds.sh`)
  are paused for the runs below.

### Prompted control and foresight (2026-11-19, planned before any run)

- **Prompted control.** D's training samples were drawn with a worked
  example of the copy design. If the base writer shown the same example at
  eval time does as well as D, training adds nothing beyond the hint. The
  base, D and control evals all used the plain prompt (checked: no design
  hints in their configs). New config `rtx5070_hist2_eval_hinted.yaml`:
  the base writer with that example, byte for byte, on every eval sample;
  compared with the base writer, both seeds of D and the control.
- **Foresight.** The hint above was written by us and names the design
  that wins. Instead, show the writer the task's own later change requests
  while drawing training samples ("these changes will be requested later;
  don't implement them now; make them easy to add"), and train on the plain
  prompt, so the writer has to write that way without seeing the future
  (context distillation; Askell et al., 2021; Snell et al., 2022). The
  writer, not us, decides how to prepare, and the editor judges it. A
  literature check found no prior use of this for maintainable code; the
  closest work prompts for maintainability (MaintainCoder) or trains on
  static quality scores (ReaL).
  - Code: `harness/src/harness/foresight.py` (a design hint's
    `$later_changes` is filled with the task's change requests; a program
    "implements a later change early" when it defines a public name or
    keyword parameter that only a later request asks for, which flags 0 of
    500 plain programs in the store), `scripts/foresight_gate.py`.
  - Prompts with every request stay under 3,800 tokens of the 8,192.
- **Gate on dev tasks**, before any training collection, with rules fixed
  now (in the configs' headers):
  - History suite (`rtx5070_hist2_dev_foresight.yaml` against the plain
    `rtx5070_hist2_dev.yaml`, whose programs are edited for this): train
    foresight writers if foresight programs that don't implement a later
    change early score at least +0.1 changes per sequence above plain
    ones, and at least half as many foresight samples pass the initial
    checks.
  - Original testbed (`rtx5070_pc_foresight.yaml` against
    `rtx5070_pc.yaml`, 2 reps per sequence): the same, or a program share
    of the variance of at least 10% and above the plain programs' (19% with
    2 reps on these dev tasks).
- **If a gate passes:** a training collection with foresight on that
  suite's train tasks, then two writers on the same samples:
  foresight-SFT (passing programs, no editor) and foresight DPO+NLL (pairs
  ranked by the editor). They are evaluated with the plain prompt against
  the base writer, the correctness-only control and D. Foresight-SFT
  against foresight DPO+NLL tells whether the editor's feedback adds
  anything beyond knowing the future. Programs that implement a
  later change early are left out of all training data. If the writer
  ignores the foresight hint, the fallback is to have it write the final
  version and delete the code the changes added.
- Script: `/home/pc/run_foresight.sh` (unit `foresight`), queued at 13:47
  after the dpoall unit.

### Prompted control result (2026-11-19)

- Run 20261119T215045Z-2661e6 (13:50 to 15:45, no infrastructure errors).
  Details in `harness/results/hist2_eval.md` ("Prompted control").
- **Four tasks out for now.** Commit c066f99 (11:27 PST today) added Usage
  sections to the reference and bug files of coin_vaults, grain_silos,
  rehearsal_setlists and server_racks, which `tests/test_headers.py`
  requires. The models never see these files, but the task hash covers
  every file, so the base, D and control trials (run on the earlier files)
  don't match. The comparisons use the other 6 tasks. `/home/pc/run_hinted4.sh`
  (unit `hinted4`) checks out the files from before c066f99 once the
  foresight gates are done, reruns the prompted writer on those 4 tasks,
  redoes the comparisons on all 10 and restores HEAD's files.
- **Result on the 6 tasks:**
  - Prompted − base: +0.46 (+0.23 to +0.68); pass rate −34 points (−58 to
    −11).
  - Seed 42 − prompted: −0.19 (−0.61 to +0.24); seed 43 − prompted: +0.15
    (−0.35 to +0.65). Control − prompted: −0.45 (−0.68 to −0.23).
  - All 31 passing prompted programs (on all 10 tasks) are copy designs.
  - Per sample (post hoc): base 0.15, prompted 0.14, control 0.12, seed 42
    0.19, seed 43 0.29. Seed 43 − prompted +0.15 (+0.01 to +0.39).
  - Within tasks and design classes (post hoc,
    `scripts/hist2_design_within.py`): D's in-place programs beat the base
    writer's in-place programs by +0.52 (seed 42, 3 tasks) and +0.66 (seed
    43, 6 tasks, +0.18 to +1.17); the control's don't (+0.01). D's copy
    programs are no better than the prompted writer's.
- **Result on all 10 tasks** (the 4-task rerun, run
  20261120T015906Z-571021, 17:59 to 18:13, with the files from before
  c066f99, restored afterwards):
  - Prompted − base: +0.56 (+0.37 to +0.75); pass rate −39 points (−54 to
    −23).
  - Seed 42 − prompted: −0.33 (−0.62 to −0.00); seed 43 − prompted: −0.03
    (−0.38 to +0.35). Control − prompted: −0.55 (−0.76 to −0.36). On the 4
    added tasks the prompted writer has 1 to 3 edited programs each,
    scoring 0.50 to 1.50.
  - Per sample (post hoc, `/home/pc/uncond10.sh`): base 0.17, prompted
    0.14, control 0.16, seed 42 0.23, seed 43 0.37. Prompted − base −0.03
    (−0.08 to +0.02); seed 43 − prompted +0.23 (+0.05 to +0.43); seed 42 −
    prompted +0.09 (−0.02 to +0.22).
  - Within design classes (post hoc): D's in-place programs beat the base
    writer's in-place programs by +0.47 (+0.24 to +0.70, 6 tasks) and +0.60
    (+0.22 to +0.99, 9 tasks), and match the prompted writer's copy
    programs (+0.04, +0.09). The control's in-place programs don't beat the
    base writer's (−0.01). D's copy programs score below the prompted
    writer's (−0.49, −0.74 to −0.24, for seed 42; −0.15 for seed 43).
- **Reading:** on the planned measure, training adds nothing beyond the
  prompt; seed 42 does worse. What it adds is getting there without the
  prompt, fewer failing samples and in-place programs the editor handles
  as well as the prompted copy programs. Per sample, seed 43 beats the
  prompt. Foresight (above) is the attempt to go beyond a hint we wrote.

### Foresight gate result and the fallback (2026-11-19)

- **History-suite gate: fails.** Run 20261120T010451Z-fd5346 (16:40 to
  17:51, no infrastructure errors; `/home/pc/gate_hist2.md`).
  - Told the later changes and asked not to implement them, the writer
    implemented them anyway: 13 of the 14 passing foresight programs define
    a name only a later change asks for (undo, seal, transfer_many, LineFull
    and others), and 13 of the 14 keep an operation log for undo.
  - Passing samples: 14 of 64 with foresight against 30 of 64 plain (0.47
    of plain's, below the half the rule asks for). On choir_sections and
    photo_albums none pass (plain: 8 of 16 each). Most fail the hidden
    tests on names already in use; the programs carry undo stacks, capacity
    limits and extra error classes, and the checks the first specification
    asks for go wrong among them (one photo_albums program looks for a
    photo name in the list of albums' photo lists, so it never finds it).
  - That leaves 1 foresight program that doesn't implement a change early,
    and it was not edited, so there is no score to compare. Both parts of
    the rule fail. So the writer doesn't ignore foresight, as we feared; it
    can't hold back.
- **Original-testbed gate: stopped** at 18:00, 10 minutes in. It uses the
  same instruction, which the history suite just showed the writer doesn't
  follow, and would have taken the GPU for 5 hours. Its samples and initial
  checks (cheap) can still be run to see whether the writer implements
  early there too.
- **Fallback, as planned:** ask for the final version, with the
  specification and every later change implemented, then send that program
  back to the writer to delete what only the changes need, keeping the rest
  (how it stores its data, any records it keeps). The candidate is the
  pared-down program, keyed by the plain prompt as before; programs where a
  later change's name survives are still left out.
  - Code: `WriterConfig.prune_prompt` (a second writer call for each hinted
    sample, with `$program` filled with the first answer's program;
    `collect._write_samples`, `foresight.fill_hint`). Left out of the writer
    key when empty, so every stored sample keeps its key (checked: the gate
    report reads the same). Tests in `tests/collection/test_collect.py`,
    `tests/test_foresight.py` and `tests/test_store.py`.
  - The second prompt for the longest dev task is about 4,000 tokens.
  - Gate `rtx5070_hist2_dev_prune.yaml`, with the same rule as above, fixed
    before the run: pared-down programs that don't implement a change early
    score at least +0.1 changes per sequence above the plain programs, and at
    least half as many samples pass the initial checks.
  - The training config `rtx5070_hist_train_foresight.yaml` (never run) now
    uses the same two prompts on three quarters of the samples.
  - Script: `/home/pc/run_prune.sh` (unit `prune`), after the 4-task
    prompted rerun. If the gate passes, `/home/pc/run_hist_fs.sh` collects
    the training samples, then trains and evaluates foresight DPO+NLL and
    foresight-SFT.
- **Second way to delete, by code.** The first 14 pared-down seed_vault
  programs (looked at before any was edited) show the writer deleting the
  history along with undo: none of the 11 we checked keeps an undo stack or
  log, so they are plain programs again. The proposal keeps "the structure
  that supports them (for example, the saved history)".
  - So `foresight.prune_program` (`WriterConfig.prune_names`) does the
    deletion instead. It cuts every function, method and class whose name
    only a later change asks for, and every one-line guard that raises one
    of those classes, by removing their lines; the rest stays as the writer
    wrote it, comments and spacing included. Tests in
    `tests/test_foresight.py` and `tests/collection/test_collect.py`.
  - On the 16 cached seed_vault final versions it cuts undo, seal, unseal,
    get_sealed and DrawerSealed (and transfer_many in 2), keeps the undo
    stack in all 16 and leaves no flagged name.
  - Gate `rtx5070_hist2_dev_prune_names.yaml`: the same first prompt, so the
    cached final versions are reused and no writer call is made. Same rule
    as above, fixed before the run. If both ways pass, the training
    collection uses the one whose programs score higher on these tasks.
  - Script: `/home/pc/run_prune2.sh` (unit `prune2`), after `prune`.
- **Deletion by the writer: fails** (run 20261120T021447Z-7f7105 and its
  editing run, 18:14 to 19:25, no infrastructure errors;
  `/home/pc/gate_prune.md`).
  - Passing samples: 15 of 64 against 30 of 64 plain, exactly the half the
    rule allows. None implements a change early.
  - On the 2 tasks where both have edited programs, the pared-down programs
    score −0.06 changes per sequence against plain (−0.12 to +0.00), short
    of the +0.1 asked for. 14 of the 15 are plain designs: the writer
    deleted the history along with undo.
  - photo_albums has no passing sample in any foresight variant (plain: 8
    of 16): given the longer prompt, the writer looks for a photo name in
    the list of the albums' photo lists, so the checks on names in use
    fail. tram_lines, where no plain sample passes, gets 6 of 16.
- **Deletion by code: fails** (19:25 to 20:11, no infrastructure errors;
  `/home/pc/gate_prune_names.md`).
  - Passing samples: 17 of 64 against 30 of 64 plain. None implements a
    change early, and all 17 keep the undo log.
  - On the 2 tasks where both have edited programs: −0.06 changes per
    sequence against plain (−0.12 to +0.00). seed_vault: 0.25 against 0.38;
    choir_sections: one program, 0.50 against 0.50. tram_lines' 6 programs
    score 0.50, where plain has none to edit.
  - Per sample, over the 4 tasks (post hoc): plain 0.21, code deletion
    0.09.
- **Verdict:** every foresight variant fails on the history suite's dev
  tasks, so by the rules fixed beforehand no foresight writer is trained
  there. Knowing the later changes, the 7B writer either implements them,
  or, once they are cut out, leaves programs (with or without the history)
  that the editor does not extend further than plain ones. Even the first
  gate's programs that already implemented undo score only a little above
  plain ones on seed_vault, the one task where both were edited (0.44
  against 0.38; `/home/pc/probe/early_scores.py`). The original-testbed gate is not run: the same
  writer and the same prompts, on tasks with less design room.

### Third training seed of D (2026-11-19, planned before the run)

- Setting D trained again on the same 83 pairs with seed 44
  (`/home/pc/run_hist2_s44.sh`, unit `s44`; configs
  `rtx5070_hist2_{dev,eval}_hist2_rpo_d_s44.yaml`), evaluated like seeds 42
  and 43, with the 4 eval tasks' files from before c066f99. This gives the
  three seeds the proposal asks for.
- Comparisons, fixed now, on the 10 eval tasks with the paired task
  bootstrap:
  1. Against the base writer and the correctness-only control, changes
     done before the first failure (as for seeds 42 and 43).
  2. Against the prompted control, the same measure.
  3. Against the prompted control, changes per writer sample (pass rate
     times mean changes, 0 for a task without an edited program;
     `/home/pc/uncond.py`). This was post hoc for seeds 42 and 43 (+0.09
     and +0.23); for seed 44 it is a test.
  4. Within tasks, D's in-place programs against the base writer's in-place
     programs (`scripts/hist2_design_within.py`); post hoc for seeds 42 and
     43 (+0.47 and +0.60), a test for seed 44.
- The report states all three seeds' results, whatever seed 44 shows.

### Third training seed result (2026-11-20)

- Run 20261120T051632Z-c1e2ad (training 20:16 to 20:43, eval 21:16 to
  00:47, 162 editing steps, no infrastructure errors; old task files
  restored afterwards). Details in `harness/results/hist2_eval.md` ("Third
  training seed").
- No passing sample on recipe_binder (base: 1 of 16) or spare_parts (base:
  14 of 16), so the planned comparisons use 8 tasks.
- The four comparisons fixed beforehand:
  1. Against base +0.45 (+0.23 to +0.69), against the control +0.41 (+0.19
     to +0.66): **confirmed.**
  2. Against the prompted writer −0.19 (−0.41 to −0.01): the prompt does
     better, as with seed 42.
  3. Per sample against the prompted writer +0.17 (−0.02 to +0.40): **not
     confirmed.**
  4. In-place programs against the base writer's +0.55 (+0.18 to +0.96, 7
     tasks): **confirmed.**
- Also: against seed 42 +0.25 (+0.06 to +0.46), against seed 43 +0.07
  (−0.10 to +0.26). Pass rate on all 10 tasks 41% (base 58%, seed 42 38%,
  seed 43 48%). Per sample against base +0.14 (−0.05 to +0.34).

### Second training round (2026-11-21, planned before the run)

- **Why.** With three seeds, training does not beat the prompted control
  on programs that pass (finding 31). But D's own plain-prompt samples
  already differ in design (about half copy, half in place on eval), and
  the editor scores its in-place programs higher. A second round trains D
  further on the editor's ranking of D's own samples on the 16 train
  tasks, so its pairs are drawn without any hint. If that writer beats the
  prompted control, training on the editing outcomes adds something the
  hint does not.
- **Collection:** `rtx5070_hist_train_round2.yaml`: D seed 42 (the setting
  chosen on dev; seeds 43 and 44 were not chosen on anything), plain
  prompt, otherwise as the first round's collection (16 samples per task,
  5 editor turns, 1 trial per sequence).
- **Pairs:** every unequal pair of mean editing scores, length-fit, as for
  D (`rtx5070_hist2_train_round2_aggregate.yaml`).
- **Training:** DPO+NLL starting from D merged into the base weights, so
  the reference model is D, with D's settings (lr 3e-5, 3 epochs, NLL
  weight 1, seed 42): `hist2_r2`. The dev rule is D's: eligible if at least
  20 dev programs pass (two thirds of the base writer's 30). If `hist2_r2`
  is not eligible, setting A (lr 2e-5, 2 epochs) is trained as
  `hist2_r2a`; the eligible one goes to the eval, or if neither is, the one
  with more passing dev programs.
- **Eval:** the 10 eval tasks with the files from before c066f99, the same
  settings as every other history-suite writer.
- **Comparisons, fixed now** (paired task bootstrap):
  1. Second round − prompted, changes done before the first failure: does
     it beat the prompt on programs that pass? (primary)
  2. Second round − prompted, per writer sample.
  3. Second round − D seed 42, changes done before the first failure: does
     the second round add anything?
  4. Second round − base writer, and − correctness-only control.
- Script: `/home/pc/run_r2.sh` (unit `r2`). The original-testbed seeds are
  paused (dpo3 seed 3 trained and exported, its eval collection 25 minutes
  in) and resume after it.
- **Progress (2026-11-23).**
  - Train collection done (13:56 to 20:13 on 11-21, no infrastructure
    errors): 117 of D's 256 samples pass the initial checks, 97 are
    edited, and the pairing gives 171 pairs (the first round had 83).
  - `hist2_r2` (D's settings): only 2 passing dev programs out of 64
    samples (the rule asks for 20). Training D further at these settings
    breaks correctness: both programs' log-probabilities fall (chosen −0.6,
    rejected −7.6 nats from D). So setting A was trained (`hist2_r2a`).
  - The machine restarted on 11-21 during `hist2_r2a`'s export, after its
    training had finished. The script was relaunched at 07:59 on 11-23; it
    skips what is done.
  - `hist2_r2a` (setting A): 10 passing dev programs (D had 20), 6 of them
    copy designs. Neither setting is eligible, so by the rule `hist2_r2a`,
    with more passing programs, went to the eval.
- **Result (2026-11-23).** Run 20261123T163249Z-c458bc (08:32 to 12:03,
  172 editing steps, no infrastructure errors).
  `harness/results/hist2_eval.md` ("Second training round").
  - No passing sample on recipe_binder and spare_parts, so the planned
    measure uses the other 8 tasks.
  - 1. Against the prompted writer: −0.08 (−0.37 to +0.17). It does not
       beat the prompt on programs that pass (0.85 against 0.93).
    2. Per sample: +0.17 (−0.02 to +0.36), 0.31 against 0.14. Not
       confirmed.
    3. Against D seed 42: +0.36 (+0.18 to +0.58). But against seeds 43
       and 44 +0.18 (−0.00 to +0.39) and +0.11 (−0.08 to +0.34), so the
       gain over seed 42 is within the spread of D's seeds.
    4. Against the base writer +0.56 (+0.34 to +0.77), the largest of any
       history-suite writer; the whole sequence works on 11% of its
       programs against 0% (+11 points, +5 to +17). Against the control
       +0.52 (+0.32 to +0.71).
  - 35% of its samples pass the initial checks on all 10 tasks (base 58%,
    D seeds 38% to 48%). Two thirds of its passing programs are in-place
    designs (D seed 42: half). They score 0.99 against the base writer's
    0.28 on the same 6 tasks (+0.71, +0.31 to +1.10); its copy programs
    score below the prompted writer's (−0.52, −0.69 to −0.34). In its own
    train collection the two designs scored about their task's mean
    (copy +0.06, in-place −0.04), so the pairs did not favor in-place
    programs as a class.

### Second-round seeds (2026-11-23, planned before the run)

- **Why.** The second round's gain over D seed 42 (+0.36) is about the size
  of the spread between D's three seeds, so one seed cannot say whether a
  second round adds anything. Seeds 43 and 44 of `hist2_r2a` answer that.
  The original-testbed seeds are paused again (dpo3 seed 3's eval was 3
  minutes in) and resume after these.
- **Writers:** `hist2_r2a_s43` and `hist2_r2a_s44`: the same pairs
  (`hist2_r2.jsonl`), the same start (D seed 42 merged into the base
  weights) and setting A (lr 2e-5, 2 epochs, NLL weight 1), with `--seed`
  43 and 44. Dev check (`--until initial`) for the record only; the
  setting is not chosen again.
- **Eval:** the 10 eval tasks with the files from before c066f99, as for
  every other history-suite writer.
- **Comparisons, fixed now:**
  1. Over seeds (`scripts/hist2_seed_pool.py`, each group's mean per task,
     paired task bootstrap): the second round's three seeds − D's three
     seeds, changes done before the first failure and per sample. Does a
     second round add anything beyond seed variation? (primary)
  2. Over seeds: the second round's three seeds − the prompted writer, both
     measures.
  3. Per seed, as for seed 42: − prompted (both measures), − D seed 42,
     − base, − control.
  4. Within designs (`scripts/hist2_design_within.py`): in-place − base
     in-place; in-place − prompted copy.
- **Computed before this plan, after D's results (post hoc):** D's three
  seeds − the prompted writer over seeds: −0.30 (−0.52 to −0.09) on
  programs that pass (8 tasks), +0.16 (+0.01 to +0.34) per sample.
- Script: `/home/pc/run_r2_seeds.sh` (unit `r2s`); the original-testbed
  seeds resume after it and the larger prompted control below
  (`/home/pc/seeds_after_h32.sh`).
- **Result (2026-11-23).**
  - Runs 20261123T223358Z-2b3c12 (seed 43) and 20261124T015414Z-3498f2
    (seed 44), 12:10 to 21:35, no infrastructure errors.
  - Dev: 9 and 12 passing programs.
  - `harness/results/hist2_eval.md` ("Second-round seeds").
  - 1. Over seeds, second round − D: +0.20 (+0.01 to +0.43) on programs
       that pass (8 tasks); per sample +0.02 (−0.07 to +0.11). A second
       round adds to D on programs that pass, just clear of 0.
    2. Over seeds, second round − prompted: −0.11 (−0.35 to +0.09) on
       programs that pass, +0.18 (+0.02 to +0.35) per sample.
    3. Per seed (43, 44):
       - − prompted: −0.00 and +0.07; per sample +0.16 (+0.01 to +0.30)
         and +0.21 (+0.04 to +0.43);
       - − D seed 42: +0.32 and +0.40;
       - − base: +0.57 and +0.64;
       - − control: +0.55 and +0.62.
    4. In-place − base in-place: +0.54 (+0.17 to +0.96) and +0.71 (+0.39
       to +1.07). In-place − prompted copy: −0.03 and +0.12.
  - Seed 42's two thirds in-place did not replicate: 52% and 56%.
  - 40% and 38% of samples pass the initial checks.

### Larger prompted control (2026-11-23, planned before the run)

- **Why.** Every trained writer is compared with the prompted writer, but
  its score on programs that pass rests on few programs: 1 passing sample
  on canal_locks, coin_vaults, rehearsal_setlists and recipe_binder, 2 or
  3 on four more tasks (31 in all). Our writers have three seeds each; the
  control has one run of 16 samples. Its own sampling noise is not
  measured.
- **Run:** `rtx5070_hist2_eval_hinted32.yaml`: the prompted writer with 32
  samples per task instead of 16. A sample's seed depends only on its
  index, so samples 0 to 15 and their trials are the ones already
  reported, and only samples 16 to 31 are new. As before, the first 8
  passing programs per task are edited, and the 4 eval tasks use their
  files from before c066f99.
- **Comparisons, fixed now** (paired task bootstrap; changes done before
  the first failure, and per sample):
  1. Each writer − the 32-sample control: D seeds 42, 43 and 44, the
     second round's seeds, the correctness-only control; and the
     32-sample control − the base writer.
  2. Over seeds (`scripts/hist2_seed_pool.py`): D's three seeds and the
     second round's three seeds − the 32-sample control.
- The 16-sample results stay as reported; the 32-sample ones are reported
  next to them, whichever way they go.
- Script: `/home/pc/run_hinted32.sh`, run after `r2s` and before the
  original-testbed seeds.
- **Result (2026-11-24).**
  - Runs 20261124T053648Z-c4564b and 20261124T183906Z-2d1feb. The machine
    restarted at about 22:30 on 11-23, and the run resumed from the store
    at 10:38 on 11-24. No infrastructure errors.
  - `harness/results/hist2_eval.md` ("Larger prompted control").
  - The new samples pass as often as the old ones: 34 of 160 (21%), 65 of
    320 in all, every passing one a copy design. On programs that pass,
    0.82 changes (16 samples: 0.84); per sample 0.15 (0.14).
  - 1. Each writer − the 32-sample control moves by 0.03 or less from the
       16-sample numbers. Second round seeds 42, 43 and 44: −0.05, +0.02
       and +0.10 on programs that pass. Per sample:
       - seed 42: +0.16 (−0.03 to +0.35);
       - seed 43: +0.15 (−0.01 to +0.31);
       - seed 44: +0.20 (+0.02 to +0.43).
       The 32-sample control − base is +0.54 (+0.31 to +0.78).
    2. Over seeds:
       - second round − 32-sample control: −0.08 (−0.39 to +0.22) on
         programs that pass, +0.17 (+0.00 to +0.34) per sample;
       - D − 32-sample control: −0.27 (−0.57 to +0.04) and +0.15 (−0.02
         to +0.35).
  - **Store reads fixed.** The readers took every stored sample under a
    writer key, so after this run the 16-sample config read all 32. They
    now read only the config's `samples_per_task` samples, and the
    16-sample config again gives its reported numbers. No other reported
    result used a key with extra samples.

### Original-testbed seeds: dpo3 seed 2 (2026-11-21)

- Run 20261121T013018Z-7db506 (01:33 on 11-20 to 06:17 on 11-21, paused
  10:13 to 17:29 at the user's request and resumed from the store; 638
  editing steps, no infrastructure errors). `harness/results/dpo3_eval.md`
  ("Second training seed").
- Against the base writer: +0.06 changes before the first failure (−0.03
  to +0.14; seed 42 +0.02), first change works +6 points (+2 to +11), pass
  rate +4 points (−0 to +10). The null result on the planned measure
  holds with a second seed.

### Original-testbed seeds: dpo3 seed 3 (2026-11-25)

- Trained on 11-21 (reward accuracy 1.00, margin 0.32). Eval paused three
  times for other runs (the second round, its seeds, and once at the
  user's request) and resumed from the store; last run
  20261125T160728Z-0b5ac2, finished 20:31 on 11-25, 649 editing steps, no
  infrastructure errors. `harness/results/dpo3_eval.md` ("Third training
  seed").
- Against the base writer: +0.00 changes before the first failure (−0.11
  to +0.13), first change works +3 points (−1 to +9), pass rate +5 points
  (−3 to +14). 6 tasks up, 10 down; race_telemetry again gains the most.
- Mean over the three seeds per task (after the results, with
  `hist2_seed_pool.py --config`): +0.03 (−0.06 to +0.14); per sample +0.06
  (−0.04 to +0.17).

### Original-testbed seeds: correctness-only seed 2 (2026-11-26)

- Trained at 20:31 on 11-25 (loss 0.042); run 20261126T050807Z-5c2c6c,
  21:08 on 11-25 to 17:20 on 11-26, 1,114 editing steps, no infrastructure
  errors. `harness/results/sft_eval.md` ("Second training seed").
- Against the base writer: +0.10 (−0.04 to +0.24; seed 42 +0.05), first
  change works +4 points (−1 to +8), pass rate +7 points (+0 to +14). 10
  tasks up, 6 down.
- Against dpo3 seed 42: +0.07 (−0.03 to +0.19). Over seeds per task
  (after the results), correctness-only minus dpo3: +0.05 (−0.02 to
  +0.12); per sample +0.05 (−0.05 to +0.16).

### Original-testbed seeds: correctness-only seed 3 (2026-11-27)

- Trained at 17:20 on 11-26 (loss 0.019); run 20261127T015636Z-186c5f,
  17:56 on 11-26 to 10:08 on 11-27, 868 editing steps, no infrastructure
  errors. `harness/results/sft_eval.md` ("Third training seed").
- None of its 16 seat_reservation samples passes, so that task drops out
  (15 tasks). Against the base writer: −0.01 (−0.11 to +0.12); against
  dpo3 seed 42: −0.04 (−0.14 to +0.06). Pass rate 158 of 256 (base 148).
- Over three seeds each (after the results): correctness-only − base
  +0.04 (−0.07 to +0.18), 15 tasks; correctness-only − dpo3 +0.03 (−0.03
  to +0.08), 15 tasks, and per sample +0.01 (−0.07 to +0.12), 16 tasks.

### Original-testbed seeds: Radon seed 2 (2026-11-28)

- Trained at 10:08 on 11-27 (reward accuracy 1.00, margin 0.41); run
  20261127T185727Z-e6e4f0, 10:57 on 11-27 to 04:18 on 11-28, 870 editing
  steps, no infrastructure errors. `harness/results/radon_eval.md`
  ("Second training seed").
- None of its 16 auction_house samples passes, so that task drops out (15
  tasks). Against the base writer: +0.00 (−0.11 to +0.15; seed 42 −0.08);
  against dpo3 seed 42: −0.02 (−0.21 to +0.13). Pass rate 126 of 256
  (seed 42 128, base 148); light_grid again drops to 3 of 16.
- After the results: over seeds 42 and 2, −0.02 (−0.13 to +0.10) against
  base on programs that pass. Per writer sample both seeds do worse than
  the base writer (−0.19, −0.38 to −0.04; −0.22, −0.40 to −0.07), from the
  lower pass rate.

### Original-testbed seeds: Radon seed 3 and the summary (2026-11-28)

- Trained at 04:18 on 11-28 (reward accuracy 1.00, margin 0.42); run
  20261128T130659Z-e080b0, 05:06 to 23:52 on 11-28, 888 editing steps, no
  infrastructure errors. `harness/results/radon_eval.md` ("Third training
  seed"). This ends `run_seeds.sh`.
- None of its 16 seat_reservation samples passes (15 tasks). Against the
  base writer: −0.08 (−0.21 to +0.05); per sample −0.17 (−0.36 to −0.01).
  Pass rate 134 of 256 (base 148).
- Over three seeds per method (after the results; tasks where any writer
  has no edited program drop out of the first measure):

  | Comparison | Changes before first failure | Per writer sample |
  |---|---|---|
  | Maintainability prompt − base | +0.00 (−0.10 to +0.10), 16 tasks | −0.02 (−0.11 to +0.06) |
  | dpo3 − base | +0.03 (−0.06 to +0.14), 16 tasks | +0.06 (−0.04 to +0.17) |
  | Correctness-only − base | +0.04 (−0.07 to +0.18), 15 tasks | +0.07 (−0.02 to +0.18) |
  | Radon − base | −0.04 (−0.13 to +0.04), 14 tasks | −0.19 (−0.37 to −0.06) |
  | Correctness-only − dpo3 | +0.03 (−0.03 to +0.08), 15 tasks | +0.01 (−0.07 to +0.12) |
  | Radon − dpo3 | −0.06 (−0.23 to +0.07), 14 tasks | −0.25 (−0.48 to −0.07) |

- `scripts/report_figures.py` now draws seeds 2 and 3 of each trained
  writer on the methods figure as open marks.

### Second editor (2026-11-29, planned before the run)

- **Why.** Every result so far uses one editor, Qwen2.5-Coder-14B, from the
  same family as the writer. If the history-suite writers' programs are
  easier to change only for that editor, the result says little about
  programs being easier to change in general. This is the task list's
  "Second editor" item.
- **Editor.** DeepSeek-Coder-V2-Lite-Instruct (16B mixture of experts,
  `deepseek-coder-v2:16b` in Ollama, 4-bit, 8k context). It was not used
  for any training, pair or choice. Everything else is as in
  `rtx5070_hist2_eval.yaml`: the editor prompt, 5 turns, one trial per
  sequence, the eval tasks' files from before c066f99. The writers'
  samples are the stored ones, so only the editing is new
  (`configs/rtx5070_hist2_*_dsc.yaml`, `/home/pc/run_dsc.sh`).
- **Usability check (dev tasks, base writer's stored programs).** The 14B
  editor gets the first change done in 46% of the 48 trials. If the second
  editor gets it done in fewer than 23% (half), it is too weak for this
  testbed: stop and report, without the eval.
- **Writers.** Base, prompted (16 samples), D seeds 42, 43 and 44, second
  round seeds 42, 43 and 44.
- **Comparisons, all with the second editor, fixed now:**
  1. Second round (three seeds, mean per task as in
     `hist2_seed_pool.py`) − base, changes done before the first failure
     on programs that pass: does the gain carry over to another editor?
  2. D (three seeds) − base, same measure.
  3. Second round (three seeds) − prompted, on programs that pass and per
     writer sample.
- Every writer's comparison with the base writer and the 14B editor's
  numbers for the same writers are reported alongside, whatever they show.

**First usability check: a reading bug, not the editor (2026-11-29).** The
first run of the check gave 2% (1 of 48 first changes; 43 of 49 steps ran
out of turns). The editor's replies were well formed, but every one of its
227 replies starts with a space, and in 202 the space comes right before
the opening fence (" ```python file=vault.py"). The harness reads a fence
only at the start of a line, so none of these replies' code was applied
and the RUN_CHECKS or DONE after it counted as code; the 6 steps that
ended normally came from replies that started with a sentence. The
earlier replies in the store (writers and the 14B editor) do this 63 times
in 89,270. Fix: the editor setting
`strip_leading_whitespace` removes the whitespace before a reply's first
character. It is on only in the `_dsc` configs and is left out of the
settings hashes when off, so no earlier result changes. The check is
repeated with the same rule (23%) and nothing else changed; the first
run's table is kept in `/home/pc/dsc_dev_unstripped.md`.

**Repeated check: DeepSeek-Coder-V2-Lite is too weak (2026-11-29).** With
its replies read, it gets the first change done in 12% of the 48 trials
(choir_sections 31%, photo_albums 6%, seed_vault 0%), against 46% for the
14B editor and the 23% rule. Its code is now applied and checked; 31 of
54 steps still run out of turns while a public check fails. As planned,
no eval with this editor.

**Second attempt: Phi-4, then Gemma 3 (2026-11-29, planned before the
run).** The question is still open, so the same plan runs with another
editor outside the Qwen family that fits the 12 GB GPU.
- **Editors.** Phi-4 (14.7B, Microsoft, `phi4:14b`, 4-bit, 8k context,
  9.8 GB on the GPU). If it fails the usability check, Gemma 3 12B
  (Google, `gemma3:12b`, 7.8 GB) with the same rule; if both fail, stop.
  Neither was used for any training, pair or choice.
- **What a probe showed.** On real first-turn prompts (12 replies, no
  tests run), Phi-4 never writes the `file=` label (```python only) and
  never sends RUN_CHECKS or DONE, even with the "files were applied"
  reminder on the next turn; Gemma 3 sent a command in 2 of 11 replies.
  The 14B editor left the command out in 2 of 6 first replies and sent
  RUN_CHECKS on the next turn each time.
- **Reply settings, on for both, off everywhere else and left out of the
  settings hashes when off:** `strip_leading_whitespace`;
  `label_single_block` (the editor may change one file, so a reply's only
  unlabelled block is that file); `check_every_reply` (code sent without a
  command is checked as if it ended with RUN_CHECKS). They change how a
  reply is read, not what the editor sees or how it is scored, and they are
  the same for every writer, so the comparisons between writers are fair.
  The usability check against the 14B editor's 46% is a little easier with
  them, since a reply without a command costs the 14B editor a turn.
- **Everything else as planned above:** the 23% rule on the same dev
  programs, the same 8 writers, the same three comparisons and the 14B
  numbers alongside (`configs/rtx5070_hist2_*_phi4.yaml` and `_gemma.yaml`,
  `/home/pc/run_editor2.sh`, results in `/home/pc/phi4_results.md`).

**Result: the gain carries over to Phi-4 (2026-11-30).** Phi-4 passed the
usability check: the first change worked in 33% of trials (choir_sections
44%, photo_albums 25%, seed_vault 31%). The eight evals ran from 08:23 on
11-29 to 10:10 on 11-30, with no infrastructure errors. Details and runs
are in `harness/results/hist2_second_editor.md`.

| Over three seeds (fixed) | Phi-4 | 14B editor, same programs |
|---|---|---|
| 1. Second round − base, programs that pass | +0.68 (+0.40 to +1.06) | +0.54 (+0.32 to +0.77) |
| 2. D − base, programs that pass | +0.28 (+0.20 to +0.37) | +0.34 (+0.17 to +0.53) |
| 3. Second round − prompted, programs that pass | +0.01 (−0.42 to +0.42) | −0.11 (−0.35 to +0.09) |
| 3. Second round − prompted, per writer sample | +0.14 (−0.07 to +0.32) | +0.18 (+0.02 to +0.35) |

- **Every writer against the base writer.** With Phi-4, every trained
  writer's interval excludes 0:
  - D: +0.19, +0.41 and +0.39.
  - Second round: +0.45, +0.89 and +0.79.
  - Prompted: +0.68.
- **Computed after the results:**
  - The trained writers' in-place programs score above the base writer's
    with Phi-4 too (+0.39 to +1.03).
  - Over the 418 programs both editors edited, a program's score under one
    editor correlates with its score under the other at 0.45 within tasks
    (0.30 to 0.58).

### Fresh-collection replication (2026-11-30, planned before the run)

- **Why.** D's three seeds were all trained on the 83 pairs of one train
  collection. Only the training seed changed, never the programs or their
  editing outcomes. Noah's run on the Nexus cluster trained D's recipe on
  a fresh collection of the same config (89 pairs) and gained +0.05 (−0.06
  to +0.18) over the base writer (`harness/results/partial_credit.md`).
  That run used other hardware and another sandbox. So we still need to
  know whether the gain is the method's or that one collection's.
- **Collections.** Two fresh draws of D's train collection
  (`rtx5070_hist_train_hints2.yaml`) on the PC:
  - samples 16 to 31 (`configs/rtx5070_hist_train_hints2_f16.yaml`);
  - samples 32 to 47 (`_f32.yaml`).

  Same writer, prompt and example split, and the same 16 train tasks,
  5 turns and one trial per sequence. New programs mean new editing
  trials. The new writer setting `writer.first_sample` draws sample
  `first_sample + i` and stores it as sample i under its own writer key.
  It is left out of the key when 0, so no earlier result changes.
- **Pairs and training.** Pairs use D's rule (every unequal pair of mean
  scores, `rtx5070_hist2_train_f16_aggregate.yaml` and `_f32`). Training
  is D's recipe exactly, with no setting chosen again: DPO+NLL, NLL weight
  1, lr 3e-5, 3 epochs, beta 0.1, seed 42, max length 3200. Writers:
  `hist2_rpo_d_f16`, `hist2_rpo_d_f32`.
- **Dev.** Writer samples on the 4 dev tasks are drawn and reported
  (passing programs, copy designs). They are not a gate: the recipe is
  fixed, so the eval runs whatever they show.
- **Eval.** As for D: the 14B editor, the 10 eval tasks, and the 4 tasks'
  files from before c066f99.
- **Comparisons, fixed now** (changes done before the first failure on
  programs that pass, paired task bootstrap):
  1. Each fresh writer − base. The gain is replicated for that collection
     if the interval excludes 0.
  2. Each fresh writer − D seed 42 (same recipe, original collection).
  3. The two fresh writers (mean per task, `hist2_seed_pool.py`) − base,
     and − D's three seeds.

  Per-sample scores, pass rates and the share of copy designs are
  reported alongside. Script: `/home/pc/run_fresh.sh`, log
  `/home/pc/run_fresh.log`.

**Result: the gain replicates at half the size (2026-12-01).** The two
collections ran from 10:43 on 11-30 to 06:27 on 12-01, with no
infrastructure errors. They have 73 and 85 passing programs (D's had 84)
and give 109 and 127 pairs (D's 83). In both, copy programs score above
their task's mean, as in D's. Details: `harness/results/hist2_fresh.md`.

| Fixed comparison | Difference | 95% interval |
|---|---:|---|
| 1. f16 − base (10 tasks) | +0.12 | +0.04 to +0.22 |
| 1. f32 − base (9 tasks) | +0.16 | +0.06 to +0.28 |
| 2. f16 − D seed 42 (9 tasks) | −0.13 | −0.26 to −0.02 |
| 2. f32 − D seed 42 (8 tasks) | −0.15 | −0.27 to −0.04 |
| 3. Fresh (2 draws) − base (9 tasks) | +0.15 | +0.06 to +0.25 |
| 3. Fresh (2 draws) − D, 3 seeds (7 tasks) | −0.25 | −0.40 to −0.12 |

- **Reported alongside:**
  - 42% and 39% of samples pass the initial checks (base 58%, D 38% to
    48%).
  - Copy designs are 24% and 33% of passing programs (D seed 42 48%).
  - Per sample, the gain over base is +0.02 (−0.07 to +0.13) over the two
    draws.
- **Computed after the results:** the fresh writers' in-place programs
  score only +0.10 and +0.19 above the base writer's (D's seeds +0.47 to
  +0.60), and their copy programs fall as far below the prompted writer's
  as D seed 42's (−0.56 and −0.57).

### Three collections together (2026-12-01, planned before the run)

- **Why.** Both fresh draws gain over the base writer, but by about half
  as much as D, and less than D in a test fixed beforehand (finding 37).
  So how much a writer gains depends on which programs and editing trials
  its pairs came from. Training on all three collections at once averages
  over that luck and gives the writer 319 pairs instead of about 100. Does
  it gain more than a writer trained on one collection?
- **Pairs.** The 83 pairs of D's collection, the 109 of f16 and the 127 of
  f32, each built within its own collection by D's rule, so two programs
  from different draws are never paired
  (`runs/rtx5070_pc/dpo/hist2_dpo_all3.jsonl`).
- **Training.** D's recipe with nothing chosen again (DPO+NLL, NLL weight
  1, lr 3e-5, 3 epochs, beta 0.1, max length 3200), with seeds 42, 43 and
  44: `hist2_rpo_d_all3`, `_all3_s43`, `_all3_s44`. Three epochs over three
  times the pairs means three times the steps.
- **Dev.** Writer samples on the 4 dev tasks for seed 42, reported, not a
  gate.
- **Eval.** As for D: the 14B editor, the 10 eval tasks, and the 4 tasks'
  files from before c066f99.
- **Comparisons, fixed now** (changes done before the first failure on
  programs that pass, mean per task over each group's writers,
  `hist2_seed_pool.py`, paired task bootstrap):
  1. All three (3 seeds) − base writer. (primary)
  2. All three (3 seeds) − D (3 seeds): do more pairs from more
     collections beat one collection's pairs?
  3. All three (3 seeds) − fresh writers (2 draws).
  4. All three (3 seeds) − prompted writer.

  Each seed against the base writer and against D with the same seed,
  per-sample scores, pass rates and the share of copy designs are
  reported alongside. Script: `/home/pc/run_all3.sh`, log
  `/home/pc/run_all3.log`. If only some seeds finish before the report is
  due, the comparisons use the seeds that did, and say so.

**Result: the same gain as one fresh collection, and steadier (2026-12-01).**
All three seeds finished, from 06:37 to 23:21 on 12-01, with no
infrastructure errors. Details: `harness/results/hist2_fresh.md`, "Three
collections together".

| Fixed comparison | Difference | 95% interval |
|---|---:|---|
| 1. All three (3 seeds) − base (8 tasks) | +0.17 | +0.12 to +0.22 |
| 2. All three (3 seeds) − D, 3 seeds (7 tasks) | −0.19 | −0.39 to −0.01 |
| 3. All three (3 seeds) − fresh, 2 draws (7 tasks) | +0.03 | −0.03 to +0.12 |
| 4. All three (3 seeds) − prompted (8 tasks) | −0.35 | −0.58 to −0.12 |

- **Reported alongside:**
  - Each seed against the base writer: +0.17, +0.19 and +0.18, each
    interval above 0. Against D with the same seed: −0.11, −0.23 and −0.22.
  - 42%, 32% and 36% of samples pass the initial checks (base 58%).
  - Copy designs are 24%, 27% and 21% of passing programs (D seed 42 48%).
  - Per sample, the gain over base is +0.02 (−0.09 to +0.13), and over the
    prompted writer +0.05 (−0.06 to +0.18).
- **Computed after the results:** the in-place programs of the three seeds
  score +0.25, +0.27 and +0.13 above the base writer's (D's seeds +0.47 to
  +0.60, the fresh writers +0.10 and +0.19).

### Correctness pairs added (2026-12-02, planned before the run)

- **Why.** Every writer trained on editing pairs passes the initial checks
  less often than the base writer: 32% to 42% of its samples, against 58%
  (findings 37 and 38). That loss cancels the gain on programs that pass,
  so per writer sample none of them gains. Can training keep the gain and
  the pass rate?
- **Pairs.** The 319 editing pairs of the three collections, plus 120
  correctness pairs from the same train collections
  (`scripts/correctness_pairs.py`): for each task with editing pairs, the
  first 4 samples that fail the initial checks, each paired with a passing
  program of the same task (the programs the editor worked on, taken in
  turn). There are 32, 40 and 48 from the original draw, f16 and f32. In
  the original draw, 32 samples have no recorded initial check and are
  skipped. The plain prompt is used, as in the editing pairs. The failing
  programs are mostly copy designs (98 of 120, against 61 of the 120
  chosen), so these pairs also lean against the copy design. 439 pairs in
  all (`runs/rtx5070_pc/dpo/hist2_dpo_all3c.jsonl`). The number per task
  was fixed here and not tuned.
- **Training.** D's recipe with nothing chosen again, seeds 42, 43 and 44:
  `hist2_rpo_d_all3c`, `_all3c_s43`, `_all3c_s44`. The NLL term now also
  falls on the passing programs of the correctness pairs.
- **Dev.** Writer samples on the 4 dev tasks for seed 42, reported, not a
  gate.
- **Eval.** As for D: the 14B editor, the 10 eval tasks, and the 4 tasks'
  files from before c066f99.
- **Comparisons, fixed now** (mean per task over each group's writers,
  `hist2_seed_pool.py`, paired task bootstrap):
  1. With correctness pairs (3 seeds) − base writer, per writer sample (a
     sample that fails the initial checks counts 0). (primary)
  2. The same on programs that pass.
  3. With − without correctness pairs (the three-collection writers, 3
     seeds), per sample and on programs that pass.
  4. With correctness pairs − D (3 seeds).
  5. With correctness pairs − prompted writer.

  Pass rates, copy shares and each seed against the base writer and
  against the three-collection writer with the same seed are reported
  alongside. Script: `/home/pc/run_all3c.sh`, log `/home/pc/run_all3c.log`.
  If only some seeds finish before the report is due, the comparisons use
  the seeds that did, and say so.

### Correctness pairs result (2026-12-02)

All three seeds finished (`harness/results/hist2_fresh.md`, "Correctness
pairs added"). The comparisons fixed before the run:

1. **Per writer sample against the base writer (primary): no gain**, +0.00
   (−0.08 to +0.08).
2. On programs that pass: +0.06 (+0.01 to +0.11), 6 tasks.
3. Against the same recipe without correctness pairs: −0.01 (−0.12 to
   +0.07) per sample, −0.10 (−0.19 to +0.00) on programs that pass.
4. Against D: −0.12 (−0.23 to −0.03) per sample, −0.31 (−0.52 to −0.13) on
   programs that pass.
5. Against the prompted writer: +0.04 (−0.04 to +0.13) per sample, −0.57
   (−0.77 to −0.37) on programs that pass.

Seeds 42 and 44 pass the initial checks almost as often as the base writer
(56% and 54%, against 58%), seed 43 41%. None of their 241 passing eval
programs is a copy design. So the pass rate comes back and the gain on
programs that pass goes with it.

### A design the system finds itself (2026-12-02, planned before the run)

- **Why.** Every history-suite gain rests on a train collection drawn with
  a worked example that we wrote. We chose its design after a probe had
  shown that the editor adds undo to a program that keeps a copy of its
  state and not to the writer's usual one. So a person picked the design
  the pairs then favour. Can the pipeline find a useful design without
  that step?
- **Reflect** (`scripts/reflect_example.py`). The frozen 14B model (the
  editor's model, temperature 0.7, fixed seeds) is shown programs of the
  train tasks drawn with the plain prompt (the three train collections'
  samples that got no example). For each program it sees the first change
  of one sequence, the editor's attempt as a diff when it failed, and how
  many of the change's hidden tests passed. Tasks where the same first
  change worked for one plain program and failed for another come first
  (a fixed shuffle), up to a fixed prompt budget. It is asked for a short
  design rule and a small complete example class for a made-up
  specification, the form of our example, naming no task, class, change
  or undo. The hint is the first answer whose example parses and that
  names none of those. Every attempt is logged in `results/reflect/`.
- **Dev check (a gate, before the collection).** The base writer draws 8
  samples per dev task, 6 of them with the hint, up to the initial checks.
  The hint is used if at least 15% of its samples pass (ours: 4 of 18 on
  three train tasks in its check, 33 of 192, 17%, over D's whole train
  collection). Otherwise the next accepted answer is tried, up
  to three. If none passes, no collection runs and that is the result.
  The hinted programs' design classes are reported, not a gate.
- **Collection.** D's train collection with the hint in place of ours: the
  same 16 train tasks, 16 samples per task with the same sample seeds, the
  hint for 3 of every 4 samples, the 14B editor with 5 turns and one trial
  per sequence. The plain quarter repeats D's plain samples. Pairs by D's
  rule (`rtx5070_hist2_train_reflect_aggregate.yaml`), plain prompt.
- **Training.** D's recipe with nothing chosen again: `hist2_rpo_d_reflect`
  with seed 42. Seeds 43 and 44 follow if they can finish before the
  report is due.
- **Eval.** As for D.
- **Comparisons, fixed now** (paired task bootstrap; over seeds with
  `hist2_seed_pool.py` if more than one seed finishes):
  1. Found-design writer − base writer, on programs that pass. (primary)
  2. The same per writer sample.
  3. Found-design writer − D (same seeds), on programs that pass: is the
     found design as useful as ours?
  4. Found-design writer − prompted writer, per writer sample.

  The hint in full, its design classes in the train collection and on
  eval, and pass rates are reported alongside. If 1 excludes 0, the
  method works without a person choosing the design. Script:
  `/home/pc/run_reflect.sh`, log `/home/pc/run_reflect.log`.
- **Hint and gate (2026-12-02, 20:18).** The first three answers named undo
  and were rejected; the fourth (attempt 3) was accepted
  (`harness/results/reflect/`). Its rule speaks of "a consistent state
  before and after any operation" and of "transactional approaches where
  multiple operations can be attempted and rolled back", but its example
  class is an ordinary in-place class (public attributes, a list for the
  order, no copy, no record of operations). The dev gate passed: 11 of 24
  hinted samples pass the initial checks (46%, bar 15%). All 13 passing
  dev programs are in-place programs. The train collection started at
  20:18 and was paused at 20:21 for the two probes below. It resumes from
  the store after them, unchanged (`/home/pc/run_reflect_main.sh`).
- **Collection, training and dev samples (2026-12-03).** The collection
  resumed at 00:03 and finished at 03:43. None of its 116 passing programs
  is a copy design (D's collection: 33 of 79). The hinted samples pass less
  often than the plain ones (70 of 192, 36%, against 46 of 64, 72%) and edit
  no better (mean score 0.32 to 0.37 per hinted slot against 0.38; against
  the task's mean −0.03 to +0.00; `/home/pc/reflect_hint_summary.md`).
  97 pairs by D's rule (D: 83). Seed 42 trained in 28 minutes (last-step
  reward accuracy 0.67). Its dev samples: 21 of 64 pass the initial checks
  (base writer 30, D 20 on the same dev samples), and all 21 are in-place
  programs (D: 10 of 20 copy designs). So the found hint changed neither the
  design nor the edit scores of the collection. The eval tests whether
  pairs without that difference still teach the writer something.
- **Seed 42 (2026-12-03, 08:43).**
  1. Found design − base, programs that pass: +0.03 (−0.08 to +0.13), 9
     tasks. Zero is inside, so the method did not work without a person
     choosing the design.
  2. Per writer sample: +0.01 (−0.06 to +0.08).
  3. Found design − D seed 42, programs that pass: −0.22 (−0.36 to −0.05);
     per writer sample −0.05 (−0.20 to +0.11).
  4. Found design − prompted, per writer sample: +0.04 (−0.05 to +0.13)
     (programs that pass: −0.54, −0.74 to −0.32).

  It passes the initial checks less often than the base writer (47%
  against 64%, −17 points, −33 to −3). None of its 65 passing eval
  programs is a copy design (D seed 42: 29 of 60). Seeds 43 and 44 follow
  (about 18:00).
- **Seed 43 (13:07).** Against the base writer on programs that pass +0.07
  (−0.06 to +0.21); against D seed 43 −0.36 (−0.62 to −0.10); pass rate 47%
  (base 64%). Seeds 42 and 43 pooled: 1. +0.05 (−0.06 to +0.16); 2. +0.01
  (−0.05 to +0.09); 3. −0.29 (−0.47 to −0.08), per sample −0.11 (−0.29 to
  +0.06); 4. +0.05 (−0.04 to +0.14) per sample.
- **Seed 44 and the result (17:37).** Seed 44: +0.00 (−0.06 to +0.08)
  against the base writer, −0.48 (−0.73 to −0.25) against D seed 44, pass
  rate 45% (base 66%). Over the three seeds:
  1. Found design − base, programs that pass: **+0.01 (−0.07 to +0.10)**,
     8 tasks. Zero is inside: the method did not work without a person
     choosing the design.
  2. Per writer sample: −0.00 (−0.05 to +0.05).
  3. Found design − D: −0.36 (−0.54 to −0.20); per sample −0.13 (−0.30 to
     +0.02).
  4. Found design − prompted, per sample: +0.03 (−0.04 to +0.10).

  None of the 189 passing eval programs of the three seeds is a copy
  design.
- **Why (post hoc, `scripts/reflect_mechanism.py`).** Their programs are
  built like the base writer's: 56% of trials on nested programs (base
  56%), 5% on not-nested private ones (base 0%); undo works in 8 of 270
  trials that reach it. The line through the 17 earlier writers' share of
  not-nested private programs and mean score predicts 0.38, 0.36 and 0.36;
  they score 0.40, 0.43 and 0.37 (correlation over 20 writers 0.87). So
  the §"Why the trained writer's copy programs edit worse" mechanism also
  accounts for writers it was not fitted on. Write-up:
  `harness/results/hist2_reflect.md`.

### Why the trained writer's copy programs edit worse (2026-12-02, probe planned before the run)

- **The puzzle.** Within tasks, every trained writer's programs that our
  classifier calls copy designs score well below the prompted writer's copy
  programs (D seeds 42, 43, 44: −0.49, −0.15, −0.26; the fresh and
  three-collection writers alike).
- **What the programs show (post hoc, `scripts/nesting_probe.py observe`).**
  The prompted writer's copy programs are copy designs: every
  state-changing method works on a deep copy of one state object and keeps
  it at the end. D's "copy" programs are not. In about 1 of their 4
  state-changing methods they copy a collection only to loop over it,
  while a composite method (consolidate, close_x, move_all) calls the
  class's own public state-changing methods (withdraw, deposit). Call such
  a program *nested*. Over every history-suite eval writer, when a
  sequence reaches the undo change, undo works in 2 of 631 trials on nested
  programs, against 213 of 920 (23%) on the others. Within writer and task, nested
  programs do worse at undo by 0.42 (0.33 to 0.51) on the trained writers
  and score 0.71 (0.53 to 0.89) lower. Holding nesting fixed, the copy label
  makes no difference (−0.07, −0.33 to +0.20, among programs that are not
  nested). 74% of D's copy-labelled trials are nested, against 32% of its
  in-place ones. That is the gap.
- **Hypothesis.** Nesting causes the undo failures. When the editor makes
  the public methods undoable, a composite call is recorded as several
  calls, and one undo takes back only the last of them.
- **Probe (`scripts/nesting_probe.py prepare`, `run`, `report`).** D's
  nested eval programs (seeds 42, 43, 44; passing, edited), at most 6 per
  task in a fixed random order. Each gets two variants that differ only in
  which method the composite methods call. Every public state-changing
  method that another method calls is split into a public method that only
  forwards its arguments and a private method holding the original body.
  - **Placebo:** the composite methods still call the public method, so
    the program stays nested.
  - **Treatment:** they call the private method, so it is not nested.

  Both variants must pass the task's initial checks. Programs that cannot
  be split mechanically are left out and counted.
- **Editor.** The history-suite eval editor (`rtx5070_hist2_eval.yaml`: the
  14B editor, 5 turns). It does the first change of sequence s1, which is
  the undo change on every eval task, once per variant. Both variants of a
  program get the same seed.
- **Comparisons, fixed now:**
  1. Treatment − placebo, the share of programs whose undo works, paired
     by program, with a 95% bootstrap over tasks and an exact sign test on
     the discordant programs (primary). If the interval is above 0, nesting
     causes the failures.
  2. Descriptive: the placebo against the stored eval trials of the same
     programs (expected about equal), and the hidden undo tests each
     variant fails most often (expected for the placebo: undo of a
     composite call as one call).
- **Timing.** It runs before the found-design run's train collection,
  which is paused and resumed unchanged. Script `/home/pc/run_nesting.sh`.
- **A second property (post hoc, found while the probe ran).** Nesting
  doesn't explain why some trained writers beat others. Undo works on the
  non-nested programs of D and the second-round writers in 33% to 58% of
  trials, and on those of the fresh, three-collection and correctness-pair
  writers in 0% to 22%. The difference that stands out is where the state
  lives. Among non-nested programs, the trained writers' programs whose
  state attributes are all private (`self._vaults`) get undo in 182 of 454
  trials (40%), and those with a public one (`self.vaults`) in 17 of 330
  (5%). The base
  writer never makes them private and never gets undo. Within writer and
  task the difference is smaller: +0.13 (+0.04 to +0.23) for undo and +0.19
  (+0.02 to +0.39) for the score, over 29 cells. (Corrected on 2026-12-03:
  the first count, 175 of 426 against 17 of 326, left out the 4 tasks that
  need their earlier files.) Across the 17 eval
  writers, the share of a writer's trials on programs that are both not
  nested and private goes with its mean score (correlation 0.86): 0% for
  the base writer (0.30), 2% to 11% for the correctness-pair writers (0.26
  to 0.41), 28% to 38% for the three-collection writers (0.48 to 0.54),
  31% to 54% for D (0.59 to 0.75) and 53% to 64% for the second round (0.73
  to 0.87).
- **Second probe (`nesting_probe.py --kind privacy`), fixed now.**
  - **Programs:** not nested, with every state attribute (the ones
    `__init__` sets on self) public, from every writer but the prompted one,
    at most 3 per task in the same fixed order. Programs that reach
    attributes by name (getattr, `__dict__`) are left out.
  - **Arms:** the original, and the same program with a leading underscore
    added to every state attribute and nothing else changed. Both must pass
    the initial checks.
  - **Run:** the same editor, step and seeding as the first probe.
  - **Comparison:** private − original, the share of programs whose undo
    works, paired, with the same bootstrap and sign test. If the interval
    is above 0, private state helps the editor add undo. If not, privacy
    only marks something else the trained writers learned.

  It runs right after the first probe, then the found-design run resumes.
- **Nesting probe result (22:00).** Undo works on 0 of 30 programs in both
  arms: treatment − placebo +0.00 (+0.00 to +0.00), no discordant programs,
  sign test p = 1. The stored eval trials of the same programs: also 0 of
  30. The hypothesis as stated is not supported. Having the composites call
  a private method instead of the public one does not help.
  - **How strong the null is.** 28 of the 30 treated programs are both not
    nested and private. That is the group with the best stored undo rate.
    On the same tasks, the trained writers' not-nested private programs
    get undo often enough that about 12 of the 24 comparable treated
    programs (11.7) should have worked (canal_locks has no such programs).
    If they behaved like those programs, the chance of 0 is about 5 in 100
    million. The treated programs behave like nested ones.
    (`scripts/undo_designs.py stored`.)
  - **One difference (descriptive, not fixed in advance).** The editor got
    its visible checks to pass on 14 treated programs against 7 placebo (9
    programs one way, 2 the other, sign test p = 0.07). The hidden undo
    tests then failed.
- **What the editor wrote (post hoc).** Two sources: the editor's last
  answer in every probe trial, and the program after the undo step in every
  stored eval trial.
  - **The undo design decides it.** Over all eval writers, undo works almost
    only when the editor saves a copy of the whole state and assigns it back
    on undo: 194 of 407 trials (48%) on not-nested private programs, 18 of
    217 (8%) on not-nested public ones. When it instead undoes by doing the
    opposite operation or by fixing single entries, undo works in 1 of 496
    trials. On nested programs even the whole-state copy fails (2 of 421).
    (`scripts/undo_designs.py stored`.)
  - **In the probe itself.** The editor wrote the whole-state copy for 20
    placebo and 17 treated programs and failed with it every time
    (`undo_designs.py probe`; the edited programs were saved by replaying
    the cached answers with `nesting_probe.py run --replay`, which gave the
    same 60 outcomes).
  - **Where the save goes.** The treated programs fail in two ways:
    - The editor puts the "save the state" line into the private body
      (`_withdraw`, `_deposit`), so one composite call saves several times.
    - It puts the line first in the one-line public method that forwards
      to the private one. The checks now sit inside the private method, so
      calls that fail are recorded as well.
  - **The pattern.** The editor adds one save line to each method that holds
    the state-changing code, after that method's own checks. That works when
    every public method holds its own checks and changes and calls no other
    state-changing method.
  - **Why the stored data can't separate the two.** None of the 528 stored
    programs that are not nested has a public method calling a private
    state-changing method. "Built from other state-changing calls" and
    "nested" always go together, and the rename only moved the call.
- **Privacy probe result (23:27).** Undo works on 1 of 28 originals and 3
  of 28 private variants: private − original +0.07 (+0.00 to +0.17), 3
  programs one way and 1 the other, sign test p = 0.63. The interval is
  not above 0, so by the rule fixed beforehand private state does not help
  the editor add undo. All 4 successes are on programs of one
  correctness-pair writer (seed 42): private on grain_silos, coin_vaults
  and server_racks, original on another grain_silos program. The
  stored eval trials of the originals: 0 of 28. Like nesting, privacy marks
  something else the stronger writers learned: renaming the attributes
  does not give a program what those writers' private programs have.
- **Third probe (`nesting_probe.py --kind inline`), fixed before the run.**
  - **Hypothesis:** undo fails because the composite methods are built from
    calls to other state-changing methods, public or private, not because
    the calls go through the public interface.
  - **Programs:** the nesting probe's 30, where each called method can be
    pasted in mechanically: simple arguments, no return before the end.
    26 qualify; 4 are left out because they return early.
  - **Arms:**
    - **Placebo:** the nesting probe's placebo, the same file. Its editor
      answers replay from the cache.
    - **Inlined:** the original program, with every statement in a public
      method that calls another state-changing method replaced by that
      method's code, arguments filled in. Private helpers that nothing
      calls any more are removed. The rest of the text is unchanged. The
      program gets longer, since checks are repeated.

    Both arms must pass the initial checks.
  - **Run:** the same editor and step, and the same seed per program as the
    nesting probe.
  - **Comparisons:**
    1. Inlined − placebo, the share of programs whose undo works, paired,
       with the same bootstrap over tasks and exact sign test (primary). If
       the interval is above 0, building composites from other
       state-changing methods causes the failures.
    2. Descriptive: the inlined programs against the treatment and the
       stored eval trials of the originals, and the hidden tests that fail.
       If the hypothesis holds, the inlined rate should come near the rate
       of not-nested private programs on these tasks (about 45%).
  - **Timing:** right after the privacy probe (about 50 minutes); then the
    found-design run resumes.
- **Inline probe result (2026-12-03, 00:04).** Undo works on 10 of the 26
  inlined programs and on none of the placebos: inlined − placebo +0.38
  (+0.10 to +0.58), 10 programs one way and none the other, sign test p =
  0.002. The interval is above 0: building composites from calls to other
  state-changing methods causes the failures.
  - **Close to the prediction.** 38%, against about 45% for not-nested
    private programs on these tasks.
  - **Spread over tasks and seeds.** coin_vaults and grain_silos 4 of 6
    each, spare_parts 1 of 2, museum_galleries 1 of 6, none on the 3
    canal_locks programs or the single programs of three tasks. D seeds
    42, 43 and 44: 5 of 9, 3 of 11, 2 of 6.
  - **The other controls on the same 26.** The placebo replayed from the
    cache gives the nesting probe's outcomes exactly. The rename
    (treatment) gets 0 of 26 and the stored eval trials of the originals 0
    of 26.
  - **What changed in the editor's answers.** It chose the whole-state copy
    about as often (19 of 26 inlined, 18 of 26 placebo). On the inlined
    programs that copy worked 10 times out of 19; on the placebos never.
    It ran out of turns on 5 inlined programs against 20 placebos, and 8
    of the 10 successes took a single answer.
  - **Not separated:** the inlined programs are longer, since each
    composite repeats the checks it used to call.
- **What this says.** The editor adds undo in one way: a save of the whole
  state in each method that holds state-changing code, after that
  method's checks. That works when each public method does its own work.
  It breaks when a composite does its work by calling other
  state-changing methods, whether public or private: the composite then
  saves several times per call, or saves before checks that now sit in
  the method it calls. Our first hypothesis named the right structure but
  the wrong feature of it: the calls going through the public interface.
  - **What stays open.** Private state is a marker of the stronger
    writers' programs, not a cause the editor responds to. The
    correctness-pair writers rarely nest (13% to 30% of their trials), but
    60% to 86% of their trials are on not-nested programs with public
    state. Undo works on 5% of those, and adding underscores barely helps.
    What else those programs lack is not identified. So composition
    explains why D's "copy" programs fail, not why the correctness-pair
    writers lost their gain.
  - **Scripts:** `nesting_probe.py observe` and `--kind
    nesting|privacy|inline`, `undo_designs.py`.

### Counterfactual pairs (2026-12-06, planned before the run)

- **Why.** Every editing pair so far compares two different programs, so
  its label mixes the design with everything else that differs, and with
  the editor's luck (95% of a trial's variance on the original testbed).
  The history-suite gains needed our worked example, and the example the
  editor's model wrote gave none (finding 41). The inline probe showed that
  editing one program in one respect, with the same seed for both versions,
  gives a clean answer (0 → 10 of 26). Here that becomes training data.
- **Programs.** The base writer's passing programs on the 16 train tasks,
  drawn without our example: the plain-prompt samples of the three train
  collections (D's, f16, f32) and every sample of the found-design
  collection (`rtx5070_hist_train_reflect.yaml`, plain or with the
  editor-written hint). Duplicates count once. Up to 6 per task, in a fixed
  shuffle (seed 20261206), taken round robin over tasks.
- **Rewrite.** Two standard refactorings that keep the behaviour, applied
  by code (`scripts/counterfactual_pairs.py`): Inline Method (each
  statement of a public method that calls another state-changing method is
  replaced by that method's code, as in the inline probe) and then
  Encapsulate Field (a leading underscore on every state attribute, as in
  the privacy probe), each where it applies. Programs that nest but cannot
  be inlined, and programs neither applies to, are left out. The rewritten
  version must pass the initial checks.
- **Labels.** The editor of D's train collection (14B, 5 turns) edits both
  versions on both sequences of the task, with the same seed for both
  versions of a sequence. A version's score is the mean over the two
  sequences of the changes done before the first failure. The version with
  the higher score is chosen; a tie gives no pair. So the editor decides
  which way each pair goes, and a refactoring that does not matter gives
  pairs either way. Labelling stops after 10 hours or when all programs
  are done; programs started are finished.
- **What we knew before.** Both refactorings were picked after §"Why the
  trained writer's copy programs edit worse", which looked at eval
  programs. The programs, labels and training use train tasks only, and
  nothing is tuned. So the eval measures whether this kind of pair teaches
  the writer the property, not whether the pipeline would find the
  refactorings blind.
- **Training.** D's recipe unchanged (DPO+NLL weight 1, lr 3e-5, 3 epochs),
  pairs with the plain prompt: `hist2_cf`, seeds 42, 43 and 44. Seed 42's
  dev samples are drawn and reported, not a gate.
- **Ablation, after the three seeds.** The same programs paired by the rule
  alone, the rewritten version always chosen (`hist2_cf_rule`), same
  recipe and seeds. It asks whether the editor's labels add anything to
  the refactorings.
- **Comparisons, fixed now** (paired task bootstrap, pooled over seeds with
  `hist2_seed_pool.py`):
  1. Counterfactual writer − base writer, on programs that pass. (primary)
  2. The same per writer sample.
  3. Counterfactual writer − D (same seeds), on programs that pass.
  4. Counterfactual writer − prompted writer, on programs that pass and
     per writer sample.
  5. Counterfactual writer − rule-paired writer (same seeds), on programs
     that pass.

  Reported alongside: the labels themselves (rewritten − original on train
  programs, sign test), pass rates, and the share of eval trials on
  programs that are neither nested nor public (`reflect_mechanism.py`'s
  table). If 1 excludes 0 the method works without a worked example; if 3
  does, it beats training with ours; if 4 does on programs that pass, it
  beats our example given at eval time.

### Counterfactual labels (2026-12-06)

- **The labels.** All 85 programs were labelled (11:01 to 20:49): 39
  inlined and made private, 46 made private. Rewritten − original, changes
  before the first failure per sequence: +0.01 (95% over 16 tasks −0.06 to
  +0.08). 10 programs did better rewritten and 9 better original; 66 tied;
  exact sign test p = 1. Undo worked, when reached, in 2 of 152 original
  trials and 5 of 151 rewritten ones. That leaves 19 counterfactual pairs
  (10 choosing the rewritten version) and 85 rule pairs.
- **Why they tie (post hoc).** On the train tasks the editor's undo almost
  never works on the base writer's plain programs, whatever their nesting
  or privacy. In D's three train collections it worked in 3 of 197 trials
  of plain-prompt programs, against 50 of 219 for programs written after
  our worked example (mean score 0.36 against 0.73;
  `scripts/train_undo_by_hint.py`). The two refactorings
  give the plain programs the eval programs' good properties, and undo
  still fails, most often `each_undo_goes_one_call_further_back`. So on
  the train tasks what lets undo work is not nesting or privacy.
- **A guess that failed (post hoc).** The worked example keeps all state in
  one attribute. Among the eval programs that are not nested, those with
  one state attribute get undo less often than those with several, within
  writer and task (−0.17, −0.33 to −0.01, 18 cells of trained writers;
  `scripts/state_container_observe.py`, run with the old eval task files).
- **Order changed, no comparison changed.** As most labels tie, the
  rule-paired writer (the more informative arm) runs seed by seed with the
  counterfactual one instead of after all three seeds.

### Copy-on-write counterfactual (2026-12-06, planned before the run)

- **Why.** The split above (50 of 219 against 3 of 197) compares different
  programs. Here the same programs get the worked example's design by a
  mechanical rewrite, so the editor's labels say whether that design itself
  makes undo work, program by program. The design is our example's, so
  this does not test whether the pipeline finds a design. It tests two
  things: whether copy-on-write causes the editor's success on the same
  program, and whether matched pairs (one program, two designs) teach the
  design better than D's pairs of different programs.
- **Rewrite** (`scripts/copy_counterfactual.py`, `cow_variant`), on the
  rewritten version of each of the 85 programs (already not nested, state
  private). Every state attribute set in `__init__` becomes a key of one
  dict, `self._state`. Every public state-changing method starts with
  `new = copy.deepcopy(self._state)`, reads and changes only `new`, and
  stores `self._state = new` before each return and at its end, so a call
  that raises changes nothing. Private helpers get the state as an
  argument; other methods read `self._state`. Programs it cannot rewrite
  safely are left out with the reason. The copy version must pass the
  initial checks. A dry run rewrites 82 of the 85 (3 call a public method
  inside a changing one).
- **Labels.** The same editor and seeds as the original and rewritten
  versions' trials (the seed depends on the program and the sequence
  only), both sequences; those trials are reused. Labelling stops after 8
  hours.
- **Label comparisons, fixed now** (mean score per program, bootstrap over
  tasks, exact sign test):
  - L1. Copy − original. (primary for the design)
  - L2. Copy − rewritten: copy-on-write alone, given not nested and
    private.
  - Undo success when reached, per version.
- **Training, if L1 gives at least 20 pairs.** Matched pairs `hist2_cow`:
  copy version against the original, the editor deciding, ties dropped.
  D's recipe unchanged, seeds 42, 43, 44, plain prompt.
- **Eval comparisons, fixed now** (paired task bootstrap, pooled over
  seeds):
  1. Copy-pair writer − base, on programs that pass. (primary)
  2. The same per writer sample.
  3. Copy-pair writer − D (same seeds), on programs that pass: matched
     pairs against D's pairs of different programs, same design.
  4. Copy-pair writer − prompted writer, on programs that pass and per
     sample.
  5. Copy-pair writer − rule-paired writer of the counterfactual pairs
     (same seeds), on programs that pass.

  Reported alongside: pass rates, the eval design classes and the
  mechanism table. If time is left after all nine writers: the copy
  version always chosen (`hist2_cow_rule`), seed 42.
- **Order.** After the counterfactual writer's seed 42: the copy labels,
  then the rule-paired writer and the copy-pair writer at seed 42, then
  seeds 43 and 44 of all three.

### Counterfactual writer seed 42, and the copy versions (2026-12-07)

- **Seed 42.** The 19 counterfactual pairs moved the writer very little
  (8 steps, final reward margin 0.02). On the eval tasks it writes like the
  base writer: 89 of 89 passing programs are plain (base 92 of 92; D at
  seed 42 writes 29 of 60 as snapshots). Changes done before the first
  failure, on programs that pass: 0.32 against the base's 0.31 (+0.01,
  −0.04 to +0.06) and against D's 0.55 (−0.23, −0.36 to −0.10). Pass rate
  63% (base 64%, D 42%). The pooled comparisons wait for seeds 43 and 44.
- **Copy versions.** 80 of the 85 programs got a copy version that passes
  the initial checks: 3 call a public method inside a changing one (as the
  dry run found) and 2 more copy versions fail the initial checks. All 16
  train tasks but `tool_crib` keep at least 2 programs. Labelling started
  at 01:32.

### Copy-on-write labels (2026-12-07)

- **All 80 labelled** (01:32 to 04:56). Same programs, same editor seeds,
  mean changes before the first failure per sequence:

  | Version | Mean score | Undo works, when reached |
  |---|---:|---:|
  | original | 0.40 | 2 of 142 |
  | inlined and private | 0.41 | 5 of 141 |
  | copy-on-write | 0.66 | 25 of 155 |

  - L1, copy − original: **+0.26** (95% over 15 tasks +0.11 to +0.43);
    30 programs better as copies, 4 better as originals, 46 tied; exact
    sign test p < 0.0001.
  - L2, copy − rewritten: +0.25 (+0.10 to +0.42); 28 against 5,
    p = 0.0001.
- **What it means.** On the train tasks, the copy-on-write design itself
  makes undo work, program by program; not nesting and private state do
  not (rewritten − original +0.01). It is the first test in this project
  where changing only a program's design, with the editor's luck held
  fixed, moves the editor's success. It also explains the 3 of 197 against
  50 of 219 split above.
- **What still fails (post hoc).** On copy versions the most failed undo
  test is `test_failed_calls_are_not_recorded` (in 80 trials); on
  originals it is `test_each_undo_goes_one_call_further_back`. Reading the
  editor's answers on copy versions (232 cached answers that keep the
  design and have an undo method; they include later changes' answers)
  shows why. The design leaves the editor one choice, where to save, and
  it mostly chooses the top of the method. Of the 1,293 public methods in
  those answers that work on a copy, 810 (63%) save before a check that
  can raise, so failed calls are recorded; 214 (17%) save after
  `self._state = new`, so they record the new state; 258 (20%) save after
  the checks and before the store, the one place that works; 11 do not
  save (`commit_counterfactual.py report`, the save table).
- **Pairs.** 34 matched pairs (30 choosing the copy version, 4 the
  original); 46 ties dropped. At least 20, so the copy-pair writer is
  trained as planned, after the rule-paired writer's seed 42. The rule
  pairs (`hist2_cow_rule`, copy always chosen) number 80.

### Commit-point counterfactual (2026-12-07, planned before the run)

- **Why.** The save table above suggests what still fails on copy
  versions: the editor must choose where to save, and in 80% of methods
  it chooses a place that does not work. One more mechanical rewrite gives
  the state a single place where it is stored, reached only by calls that
  passed their checks. If the editor saves there, failed calls are never
  recorded and the old state is what gets saved. The idea comes from
  reading these programs' copy answers (post hoc); the new trials are new
  data, on train tasks only.
- **Rewrite** (`scripts/commit_counterfactual.py`, `commit_variant`), on
  each copy version: a private method `_commit(self, new)` whose body is
  `self._state = new`, placed after `__init__`, and every
  `self._state = new` of a public method replaced by `self._commit(new)`.
  Nothing else changes, and the program behaves the same. The commit
  version must pass the initial checks. A dry run rewrites all 80.
- **Labels.** The same editor and seeds as the other three versions, both
  sequences, up to 8 hours.
- **Comparisons, fixed now** (mean score per program, bootstrap over
  tasks, exact sign test):
  - L3. Commit − copy. (primary)
  - L4. Commit − original.
  - Undo success when reached, per version, and the save table for the
    commit versions' answers.

  If L3's interval is above 0, a single commit point is a second design
  property, beyond copy-on-write, that the editor's success depends on,
  and it can be stated without naming undo ("store the state in one
  method, called last"). No writer is trained on these labels in this run.
- **Order.** After the seed-42 round (rule-paired and copy-pair writers),
  before seeds 43 and 44. The order changes no comparison.

### Rule-paired writer seed 42 (2026-12-07)

- The 85 rule pairs (rewritten version always chosen) moved the writer far
  more than the 19 editor-decided ones (32 steps, final reward margin 3.3
  against 0.02), but not toward anything the editor rewards. On the eval
  tasks, on programs that pass: 0.30 against the base's 0.31 (−0.01,
  −0.08 to +0.07) and D's 0.55 (−0.25, −0.44 to −0.07). It passes the
  initial checks less often (40% against 64%; −24 points, −42 to −6). All
  58 passing programs are plain. One pair was longer than 3,200 tokens,
  so the length check was raised to 4,096, as the run script allows.

### Copy-pair writer seed 42, and the mechanism line (2026-12-07)

- **Copy-pair writer.** The 34 matched pairs (30 choosing the copy
  version) moved it little: 13 steps, final reward margin 0.24, reward
  accuracy 0.5 on the last batch. None of its 81 passing eval programs is
  a copy design (D at seed 42: 29 of 60). On programs that pass: 0.35
  against the base's 0.31 (C1, +0.04, −0.03 to +0.11), against D's 0.55
  (C3, −0.21, −0.38 to −0.05), against the prompted writer's 0.88 (C4,
  −0.53, −0.73 to −0.32), and against the rule-paired writer of the
  counterfactual programs (C5, +0.04, −0.02 to +0.12). Per writer sample
  against the base: +0.01 (−0.05 to +0.07). Pass rate 56% (base 64%).
  Seeds 43 and 44 follow. So far, matched pairs whose chosen side is a
  mechanical rewrite do not teach the design that D's pairs of the
  writer's own programs taught.
- **The rule-paired writer is far off the mechanism line** (post hoc,
  `reflect_mechanism.py`). It learned the property its pairs reward: 65%
  of its eval trials are on programs that are not nested and keep all
  state private (base 0%; first-round writers 31% to 54%, second-round
  53% to 64%). The line over the 17
  earlier writers predicts 0.75 for that share; it scores 0.32, and undo
  works in 2 of 80 trials that reach it. With the three new writers the
  correlation over 20 writers drops from 0.86 to 0.76. So on the eval
  tasks too, not nesting and private state went with success in the
  earlier writers without causing it, as the train-task labels above
  showed. Those writers' good programs had something else, which the
  copy-on-write labels point to.

### Copy rule-pair writer (2026-12-07, planned before the run)

- The plan above runs it if time is left after the nine writers; it is
  now queued after them, with the comparisons fixed here. D's recipe,
  seed 42, on the 80 copy rule pairs (`hist2_cow_rule`: each program's
  copy version always chosen over its original, whatever the editor did).
  It asks whether more matched pairs of the copy design, 80 against 34,
  teach the writer the design.
- **Comparisons** (paired task bootstrap, `hist2_seed_pool.py`):
  - R1. Copy rule-pair writer − base, on programs that pass (primary)
    and per writer sample.
  - R2. − copy-pair writer, seed 42.
  - R3. − D, seed 42.

  Reported alongside: the eval design classes (how many passing programs
  are copy designs) and the mechanism table.

### Commit-point labels (2026-12-07)

- **All 80 labelled** (13:38 to 17:30), the same editor and seeds as the
  other three versions:

  | Version | Mean score | Undo works, when reached |
  |---|---:|---:|
  | original | 0.40 | 2 of 142 |
  | inlined and private | 0.41 | 5 of 141 |
  | copy-on-write | 0.66 | 25 of 155 |
  | copy-on-write, one commit point | **1.38** | **121 of 156** |

  - L3, commit − copy (primary): **+0.72** (95% over 15 tasks +0.53 to
    +0.89); 59 programs better with the commit point, 4 better without,
    17 tied; exact sign test p < 0.0001.
  - L4, commit − original: **+0.98** (+0.79 to +1.13); 68 against 1,
    11 tied.
- **Where the editor saves** (the save table, planned for the commit
  versions). Of 2,162 public methods that work on a copy, in 388 cached
  answers on commit versions, 1,965 (91%) save after the checks and before
  the store, the place that works (copy versions: 20%); 160 (7%) save
  before a check that raises (copy: 63%); 36 (2%) after the store (copy:
  17%).
- **What it means.** Adding one three-line private method, which changes
  nothing about what the program does, takes undo from working in 16% of
  the trials that reach it to 78%, on the same programs with the editor's
  luck held fixed. The commit point gives the editor one place to put the
  save, and that place is the right one. So the editor's success depends on
  two design properties, each stated without naming undo: the state is
  changed on a copy (copy-on-write), and it is stored in one method, called
  last (a commit point). Neither is what the earlier writers' good
  programs were marked by (not nested, private state).
- **What still fails (post hoc).** Undo fails in 35 of the 156 commit
  trials that reach it: 16 run out of turns, 18 fail new tests, 1 breaks
  old ones. The most failed test is an edge case the commit point does not
  settle, that a call that moves nothing still counts as a call
  (`test_undo_of_a_transfer_all_that_moved_nothing`, 9 trials). Two tasks
  hold most failures: `study_groups` (0 of 10) and `blood_fridges` (3 of
  12); 9 of the 15 tasks get undo in all or all but one trial.
- Figure: `harness/results/figures/counterfactual_versions.png`
  (`scripts/counterfactual_figure.py`).

### Commit-pair writer and commit hint (2026-12-07, planned before the run)

- **Why.** The labels above find the design that causes the editor's
  success on train tasks. Two questions follow, one per run:
  1. Does the design help on the eval tasks, in programs the writer wrote
     itself? The **commit hint**: the base writer with the prompted
     control's worked copy example, changed only so the copy is stored by
     `self._commit(new)` through a three-line private method
     (`configs/rtx5070_hist2_eval_hinted_commit.yaml`). No training.
  2. Can D's recipe teach it? The **commit-pair writer**: D's recipe
     (DPO+NLL, weight 1, lr 3e-5, 3 epochs), seed 42, on the 69 commit
     pairs (`hist2_commit`, `commit_counterfactual.py pairs`: each
     program's commit version against its original, by the editor's
     scores; 68 choose the commit version, 1 the original, 11 ties
     dropped). Train tasks only. The copy pairs (34) did not teach their
     design (none of the copy-pair writer's 81 passing eval programs is
     copy-on-write); these pairs are twice as many and each carries the
     design that works.
- **Comparisons, fixed now** (`hist2_seed_pool.py`, paired task bootstrap,
  on programs that pass and per writer sample):
  - K1. Commit-pair writer − base. (primary for the writer)
  - K2. − D, seed 42.
  - K3. − copy-pair writer, seed 42.
  - H1. Commit hint − copy hint (the prompted control). (primary for the
    hint)
  - H2. Commit hint − base.

  Reported alongside: each writer's passing eval programs by design
  (`commit_counterfactual.py designs`: commit point, copy-on-write, other;
  checked on the four versions, 80 of 80 each classified as built). Before
  this run: base 0 of 92 copy-on-write, D 0 of 60, copy-pair writer 0 of
  81, prompted 31 of 31 (all copy-on-write, none with a commit point).
  If the commit-pair writer's commit-point share stays near 0, D's recipe
  on mechanical pairs does not move the writer to the design, whatever
  K1 says. If H1 is above 0, the commit point also helps on new tasks.
- **Order.** The commit-pair writer, then the commit hint, then seeds 43
  and 44 of the three earlier writers, then the copy rule-pair writer. The
  seed-43 counterfactual writer, in training when this was set, is stopped
  and trained again from the start later (same seed and data). The order
  changes no comparison.

### Name control for the commit point (2026-12-07, planned before the run)

- **Why.** The commit method's name may be doing the work: "commit" is a
  word from transactions, and it may tell the editor where a save belongs,
  rather than the structure (one method that stores the state, called
  last). If the name does the work, the finding is about vocabulary, not
  design.
- **Rewrite** (`commit_counterfactual.py prepare --setter`): the commit
  version's rewrite with the method named `_set_state`, as a plain setter
  would be. Built from the same copy versions; each is the commit version
  with the name changed and nothing else (checked). 80 of 80 pass the
  initial checks.
- **Labels.** The same editor and seeds as the other four versions, both
  sequences, up to 8 hours (`run --setter`).
- **Comparisons, fixed now** (mean score per program, bootstrap over
  tasks, exact sign test):
  - N1. Setter − commit. (primary)
  - N2. Setter − copy.
  - Undo success when reached, and the save table row for the setter
    versions' answers (answers with the rewrite's own
    `def _set_state(self, new):` line).

  If N2's interval is above 0 and N1's includes 0, the structure does the
  work and the name does not. If N1's interval is below 0, the name does
  part of it; the share of the commit gain the structure keeps is
  N2 / L3 (L3 = +0.72).
- **Order.** After the commit hint, before seeds 43 and 44. The order
  changes no comparison.

### Commit-pair writer seed 42 (2026-12-07)

- **Training.** The 69 pairs moved it far: 26 steps, final reward margin
  4.7, reward accuracy 1.0 (the copy-pair writer: 0.24 and 0.5). One pair
  was longer than 3,200 tokens, so the length check was raised to 4,096.
- **The comparisons fixed before the run** (9 tasks with passing programs
  on programs that pass, 10 per writer sample):

  | Comparison | On programs that pass | Per writer sample |
  |---|---|---|
  | K1. − base (primary) | **0.50 against 0.31, +0.20 (+0.02 to +0.40)** | +0.11 (+0.01 to +0.22) |
  | K2. − D, seed 42 | 0.50 against 0.55, −0.05 (−0.23 to +0.17) | +0.05 (−0.09 to +0.21) |
  | K3. − copy-pair writer, seed 42 | 0.50 against 0.35, +0.16 (−0.07 to +0.41) | +0.10 (−0.01 to +0.23) |

  It passes the initial checks as often as the base (60% against 64%;
  −3 points, −15 to +9) and more often than D (42%; +19, +4 to +33). It is
  the first writer trained on rewritten programs that gains over the
  base, and it gains about as much as D at seed 42.
- **But it writes no commit points.** None of its 87 passing eval programs
  has one, and none is copy-on-write (none of its 160 samples has a commit
  point). The plan above says how to read that: D's recipe on these pairs
  did not move the writer to the design, whatever K1 says.
- **What it learned instead (post hoc).** D's kind of program. Base: no
  program uses `copy.deepcopy`. D: 79 of 160. Commit-pair writer: 99 of
  160, mostly getters that return a copy (85 such returns; D 73) and a few
  methods that store a copy back on the object (14; D 17). By the older
  design classes, 51% of its passing programs are snapshot designs (D 48%).
  On the mechanism table, 25% of its eval trials are on programs that are
  not nested and keep their state private, and the line over the earlier
  writers predicts 0.49 for that share; it scores 0.50 (the rule-paired
  writer: 65%, predicted 0.75, scored 0.32). Undo works in 9 of the 104
  trials that reach it (base 0 of 116).
- **What it means.** Training on pairs whose chosen side has a commit point
  gave the writer D's gain but not the commit point. What carried over to
  new specifications is what the chosen programs share at the surface
  (copying state with `copy.deepcopy`), not the structure that made the
  editor succeed on them.
- **Where it learned the design at all (planned now, before the run).**
  The writer's samples on the 16 train tasks (8 per task, the plain prompt
  of its pairs) and the 4 dev tasks (16 per task), up to the initial checks
  only, no editor (`configs/rtx5070_hist2_train_hist2_commit.yaml`,
  `configs/rtx5070_hist2_dev_hist2_commit.yaml`). Reported: commit-point
  share of all samples and of passing programs
  (`commit_counterfactual.py designs`, which now also counts all samples).
  If train-task samples have commit points and dev samples do not, it
  learned the programs it was trained on but not a design it applies to
  new specifications. If neither has them, it never learned to write the
  design, even on its own training prompts. Runs after the commit hint,
  before the name control.
- **Result (2026-12-08): it never learned to write the design.** On the
  16 train tasks, the prompts of its own pairs, 1 of its 128 samples has a
  commit point (73 pass the initial checks; 1 of those is a commit-point
  design, none copy-on-write). On the dev tasks 0 of 63 (22 pass). So the
  pairs did not fail only to carry over to new specifications: although
  the writer ranks every training pair the right way round (reward
  accuracy 1.0; on the last batch the chosen programs' log-probability is
  42 nats above the original writer's), it does not write the chosen kind of program when it
  samples, even for the same prompt. What it does write differently is the
  copying it shares with D.

### Commit hint (2026-12-08)

- **The comparisons fixed before the run** (5 tasks where both writers have
  passing programs; per writer sample over all 10, a sample that fails the
  initial checks counting 0):

  | Comparison | On programs that pass | Per writer sample |
  |---|---|---|
  | H1. Commit hint − copy hint (primary) | **1.83 against 0.73, +1.10 (+0.45 to +1.70)** | **+0.40 (+0.03 to +0.83)** |
  | H2. Commit hint − base | 1.83 against 0.26, +1.57 (+1.01 to +2.01) | +0.37 (−0.02 to +0.80) |

  On those 5 tasks the first change works in 82% of trials (base 26%, copy
  hint 44%) and the whole sequence in 45% (base 0%, copy hint 15%). Undo
  works in 54 of the 62 trials that reach it (87%; copy hint 11 of 50,
  base 0 of 116). All 160 samples have a commit point, and all 41 passing
  programs are commit-point designs.
- **The cost is correctness, and it is all or nothing per task.** 41 of 160
  samples pass the initial checks (base 92 of 158, copy hint 31 of 160):
  7 to 13 of 16 on bike_docks, museum_galleries, server_racks and
  spare_parts, 1 on recipe_binder (base 1 too), and 0 of 16 on canal_locks,
  coin_vaults, grain_silos, rehearsal_setlists and tour_itineraries
  (post hoc). On those five, almost every failing program fails the tests
  of the method that moves everything from one container into another and
  removes the source (merge, consolidate, close, demolish): every program
  on three of them, 14 of 16 on the other two. Without the hint the writer builds such
  a method by calling its own public methods, which the hint forbids and
  which is what makes undo fail later (§7.8). Written in one piece on the
  copy, the 7B writer gets it wrong.
- **What it means.** On new specifications the writer wrote itself, the
  commit point does what it did on the rewritten train programs: the 14B
  editor adds undo to almost every program that has one. H1 is above 0, so
  the commit point helps on new tasks beyond copy-on-write. What limits it
  is the writer's own correctness on composite methods.

### Hint distillation (2026-12-08, planned before the run)

- **Why.** Training on matched pairs did not teach the commit point (the
  commit-pair writer: 0 of 87), but a prompt does (160 of 160). Can the
  writer learn it from its own hinted programs, so that it writes the
  design without the hint? The commit-pair writer's chosen programs were
  mechanical rewrites of programs it wrote without the design; these are
  programs it wrote itself with the design.
- **Data.** The base writer with the commit hint
  (`configs/rtx5070_hist2_train_hinted_commit.yaml`) on the 16 train tasks,
  16 samples per task, up to the initial checks only (no editor). The first
  8 passing programs per task (`scripts/sft_programs.py`), each with the
  plain prompt, as the correctness-only writer's data. Train tasks only;
  no eval task is seen and nothing here was chosen on eval results (the
  hint was fixed before its eval).
- **Training.** The correctness-only writer's recipe (`train_sft`, lr 3e-5,
  3 epochs, seed 42; 4,096 tokens if a program is longer than 3,200), so
  the two writers differ only in their programs: hist2_sft's are the
  writer's passing programs of the hint2 collection, of both designs.
  Export and eval as the other writers (`configs/rtx5070_hist2_eval_hist2_distill.yaml`,
  the plain prompt).
- **Comparisons, fixed now** (`hist2_seed_pool.py`, paired task bootstrap,
  on programs that pass and per writer sample):
  - S1. Distilled writer − base. (primary)
  - S2. − correctness-only writer (hist2_sft; same recipe, programs
    without the design).
  - S3. − commit-pair writer, seed 42.
  - S4. − commit hint (how much of the hint the weights carry).

  Reported alongside: its passing eval programs by design and all samples
  with a commit point (`commit_counterfactual.py designs`), its pass rate,
  undo when reached; the train-task samples by design. If it writes
  commit points on the eval tasks without the hint and S1 is above 0, the
  writer can learn the design from its own programs, where matched pairs
  of rewrites did not teach it. If it writes none, the design so far only
  comes from the prompt. If fewer than 20 programs pass, it is not trained.
- **Order.** After the name control, before seeds 43 and 44. The order
  changes no comparison.

### Name control (2026-12-08)

- **The comparisons fixed before the run** (the 80 programs with all five
  versions edited on both sequences, 15 train tasks; labels took 4 of the
  8 hours):

  | Version | Mean changes before the first failure | Undo works, when reached |
  |---|---:|---:|
  | Copy-on-write | 0.66 | 25 of 155 (16%) |
  | Commit point, `_commit` | 1.38 | 121 of 156 (78%) |
  | Commit point, `_set_state` | 1.31 | 110 of 153 (72%) |

  - N1. Setter − commit (primary): **−0.07 (−0.18 to +0.03)**; 14
    programs better as the setter, 21 as the commit version, 45 ties;
    sign test p = 0.31.
  - N2. Setter − copy: **+0.64 (+0.41 to +0.87)**; 55 to 7, 18 ties;
    p < 0.0001.

  Where the editor saves the state, per public method that works on a
  copy: setter versions 6% before a check that can raise, 84% after the
  checks and before the store, 10% after the store, 0% no save (1,914
  methods in 354 answers; commit 7%, 91%, 2%, 0%; copy 63%, 20%, 17%, 1%).
- **What it means.** N2's interval is above 0 and N1's includes 0, so by
  the reading fixed beforehand the structure does the work and the name
  does not. The setter keeps 0.64 / 0.72 = 89% of the commit point's gain
  over copy-on-write. The editor puts its save in the right place for a
  method called `_set_state` almost as often as for one called `_commit`;
  the small difference that is there (10% of saves after the store against
  2%) is where the word "commit" may still help a little, within the
  interval of N1.

### Hint distillation: training (2026-12-08)

- **Data.** With the commit hint, 255 of the base writer's 256 train-task
  samples have a commit point, and 40 pass the initial checks (16%), all
  commit-point designs: 0 of 16 on study_groups, bus_routes,
  seating_chart, folder_tree and tool_crib; 8 on aquarium_tanks and
  quiz_rounds. So the writer has 40 programs from 11 tasks (the plan's
  minimum was 20).
- **Training.** 15 steps (3 epochs), final loss 0.12, 387 s. Exported
  and in eval since 07:23.

### Distilled writer on its own prompts (2026-12-08, planned after 6 of its eval samples)

- **Why.** If the distilled writer writes no commit points on the eval
  tasks, it may have learned the design only for the prompts of its 40
  programs, or not at all. The check that told these apart for the
  commit-pair writer (1 of 128 on its own prompts) is repeated. Planned
  after seeing its first 6 eval samples (coin_vaults; none with a commit
  point), before any other result.
- **Samples.** The distilled writer with the plain prompt on the 16 train
  tasks (8 per task; its programs come from 11 of them) and the 4 dev
  tasks (16 per task), up to the initial checks
  (`configs/rtx5070_hist2_train_hist2_distill.yaml`,
  `rtx5070_hist2_dev_hist2_distill.yaml`).
- **Reported:** samples with a commit point and passing programs by
  design (`commit_counterfactual.py designs`), beside the commit-pair
  writer's train check. If it writes commit points on its train prompts
  but not on new ones, it learned the design for the prompts it saw; if
  on neither, 40 programs did not teach it.
- **Order.** After the distilled writer's eval and comparisons and the
  chosen-program SFT writer's seed 42 (added later, "SFT on the editor's
  chosen programs"), before the helper hint and the second editor.

### Commit hint with helpers (2026-12-08, planned before the run)

- **Why.** The commit hint's cost is correctness: no program passes on 5
  of the 10 eval tasks, and on the train tasks (hint distillation's
  samples) 40 of 256 pass, none on 5 of 16. There too the failing
  programs fail the composite that moves everything out of one container
  (seal_hold, clear_bed, decommission_rack, merge_teams, ...). Written by
  hand on the copy, it goes wrong in simple ways: in 2 of the 3
  wine_cellar programs read, the move overwrites the target's counts
  instead of adding to them. Without the hint the writer reuses its own
  public methods there, which is the design that defeats undo (§7.8).
  Private helpers that take the copy and change it would let a composite
  reuse code with one commit.
- **Where the idea came from.** The post hoc reading of the commit hint's
  eval failures (test names only, `harness/results/commit_point_eval.md`);
  the cause was read and the hint written on train tasks only.
- **Hint** (`configs/rtx5070_hist2_eval_hinted_commit2.yaml`): the commit
  hint's example and specification, restructured so that each check and
  change is a private helper on the copy (`_check`, `_put`, `_take_all`)
  and `put` and `move_all` are built from them on one copy, then
  `self._commit(new)`; one sentence added to say so. The commit design
  check counts the example as a commit point. Base writer, no training.
- **Gate (train tasks, no editor).** The base writer with this hint on the
  16 train tasks, 16 samples each, up to the initial checks
  (`rtx5070_hist2_train_hinted_commit2.yaml`). It goes to the eval tasks
  only if more samples pass than with the first commit hint (40 of 256)
  and at least 90% of all samples have a commit point.
- **Eval.** As the commit hint: 10 eval tasks, 16 samples, at most 8
  programs per task edited by the 14B editor, the 4 eval tasks' files from
  before c066f99.
- **Comparisons, fixed now** (`hist2_seed_pool.py`, paired task
  bootstrap):
  - V1. Helper hint − commit hint, per writer sample (a sample that fails
    the initial checks counts 0). (primary: the aim is correctness)
  - V2. Helper hint − commit hint, on programs that pass.
  - V3. Helper hint − copy hint, both ways.
  - V4. Helper hint − base writer, both ways.

  Reported alongside: passing samples per task, designs and samples with
  a commit point, undo when reached. If V1 is above 0, helpers remove part
  of the correctness cost. If V2 is below 0, they cost some of what the
  commit point gives the editor.
- **Order.** After the distilled writer's check, before the second
  editor. If the gate fails, the gate's numbers are reported and the eval
  is skipped.

### Second editor on the commit point (2026-12-08, planned before the run)

- **Why.** Every counterfactual label comes from one editor,
  Qwen2.5-Coder-14B, of the writer's own model family. If the commit point
  helps because of something about how Qwen models edit, it is a fact about
  one editor, not about the code. Phi-4 (14B, Microsoft) passed the
  usability check of "Second editor" (first change 33% on the dev tasks,
  against the 14B's 46%) and edited every history-suite writer there.
- **A. The commit hint on the eval tasks.** The commit hint's stored eval
  samples, edited by Phi-4 with its reply settings
  (`configs/rtx5070_hist2_eval_hinted_commit_phi4.yaml`), and the 4 eval
  tasks' files from before c066f99 as for every history-suite eval. The
  copy hint and the base writer were already edited by Phi-4.
  - P1. Commit hint − copy hint, both edited by Phi-4. (primary of A)
  - P2. Commit hint − base writer, edited by Phi-4.

  `hist2_seed_pool.py`, on programs that pass and per writer sample; undo
  when reached (`reflect_mechanism.py`).
- **B. The same train programs.** The original, copy and commit versions
  of the 80 programs with all four versions labelled by the 14B, edited by
  Phi-4 on the same sequences with the same seeds
  (`scripts/editor_counterfactual.py`, `configs/rtx5070_hist_train_hints2_phi4.yaml`,
  its own label store). Each program gets all three versions before the
  next; up to 14 hours.
  - Q1. Commit − copy. (primary of B)
  - Q2. Copy − original.
  - Q3. Commit − original.

  Mean changes before the first failure per program, bootstrap over tasks,
  exact sign test, as L3 and L4; undo when reached per version; the save
  table for Phi-4's answers.

  If Q1's interval is above 0, the commit point helps an editor of another
  family too, and the effect belongs to the code. If it includes 0 while
  the 14B's L3 on the same programs is above 0, the effect is specific to
  the 14B editor, at least in its size. P1 says the same for the writer's
  own programs on new tasks.
- **Order.** After hint distillation, the distilled writer's check and
  the helper hint, before the seed-43 writers.

### Commit-pair writer seeds 43 and 44 (2026-12-08, planned before the run)

- **Why.** K1 at seed 42 (+0.20, +0.02 to +0.40) is the only gain of a
  writer trained on rewritten programs, and the gains of D and the second
  round moved by seed. One seed does not show it.
- **Training.** The same 69 pairs and recipe (`hist2_commit.jsonl`, D's
  recipe), seeds 43 and 44; each exported and evaluated as seed 42.
- **Comparisons, fixed now** (`hist2_seed_pool.py` over the seeds done,
  paired task bootstrap): K1 three seeds − base (primary), K2 − D (same
  seeds), K3 − copy-pair writer (same seeds); and the designs of every
  seed's samples (commit points in all samples).
- **Order.** In each seed's round, after that seed's copy-pair writer.

### SFT on the editor's chosen programs (2026-12-08, planned before the run)

- **Why.** D's 83 pairs mostly prefer the copy design: 74 of their chosen
  programs are copy (snapshot) programs, against 26 of the rejected ones
  (`design_classes.classify`). The correctness-only writer (hist2_sft) saw
  the first 8 passing programs per task, 37 of 83 of them copy programs,
  so no writer so far was fine-tuned only on the programs the editor
  preferred. This is the plain way to use the editor (rejection-sampling
  or best-of-n fine-tuning), and it separates D's two terms: D's NLL term
  is exactly this loss on these programs with these weights, so the writer
  is D without the preference term.
- **Data.** The chosen program of each of D's 83 pairs
  (`runs/rtx5070_pc/dpo/hist2_dpo.jsonl`), with the pair's plain prompt
  (`scripts/chosen_programs.py`): 83 rows, 29 distinct programs from 10
  train tasks, the same number of rows as hist2_sft. Train tasks only;
  nothing here looks at eval results.
- **Training.** hist2_sft's recipe (`train_sft`, lr 3e-5, 3 epochs, seed
  42; 4,096 tokens if a program is longer than 3,200), so it differs from
  hist2_sft only in which programs it sees. Export and eval as the other
  writers (`configs/rtx5070_hist2_eval_hist2_chosen_sft.yaml`, the plain
  prompt, the 14B editor, the 4 eval tasks' files from before c066f99).
  Seeds 43 and 44 on the same rows afterwards, as D has three seeds.
- **Comparisons, fixed now** (`hist2_seed_pool.py`, paired task
  bootstrap, on programs that pass and per writer sample):
  - T1. Chosen-program SFT − correctness-only SFT (primary): the same
    recipe and number of rows; only the editor's choice differs.
  - T2. D − chosen-program SFT (same seeds): what the rejected programs
    add through the preference term.
  - T3. Chosen-program SFT − base.

  Reported alongside: passing eval programs by design
  (`design_classes.py`), pass rate, undo when reached
  (`reflect_mechanism.py`). Reading: T1 above 0 means the editor's choice
  helps even without pairs; T2 above 0 means the contrast with the
  rejected program adds to that; T2 near 0 with T1 above 0 means the
  preferences work through which programs are imitated. After all three
  seeds, T1 and T2 are pooled over seeds (`pooled()`).
- **Order.** Right after hint distillation's comparisons (seed 42), before
  the distilled writer's check; seeds 43 and 44 first in their rounds.

### Hint distillation: result (2026-12-08)

- **Eval** (run 20261208T152347Z-72cc78, 07:23 to 11:33, the 10 eval
  tasks with the plain prompt). The distilled writer writes a commit
  point in **0 of its 158 samples** (the commit hint: 160 of 160); its 74
  passing programs are all of the other designs.
- **Comparisons fixed beforehand** (`hist2_seed_pool.py`, paired task
  bootstrap; 9 tasks on programs that pass, 10 per writer sample):

  | Comparison | On programs that pass | Per writer sample |
  |---|---|---|
  | S1. Distilled − base (primary) | +0.07 (−0.02 to +0.16) | −0.00 (−0.05 to +0.05) |
  | S2. − correctness-only SFT | +0.05 (−0.04 to +0.15) | +0.01 (−0.04 to +0.08) |
  | S3. − commit-pair writer | −0.13 (−0.37 to +0.09) | −0.11 (−0.25 to +0.01) |
  | S4. − commit hint | −1.88 (−2.06 to −1.71; 4 tasks) | −0.37 (−0.84 to +0.05) |

  Samples passing the initial checks: 51% against the base writer's 64%
  (−12 points, −21 to −3).
- **Mechanism** (`reflect_mechanism.py`): 17% of its trials are on
  programs with no nesting and all state private (base 0%, commit hint
  100%), and undo works in 5 of the 102 trials that reach it (base 0 of
  116, commit hint 54 of 62). The share line predicts 0.44 from that
  share; it gets 0.37.
- **Reading, by the rule fixed beforehand.** It writes no commit points,
  and S1's interval includes 0: the design so far only comes from the
  prompt. Fine-tuning on 40 of the writer's own commit-point programs (15
  steps) moved a little of the surface (private state, a few undos) and
  cost 12 points of correctness, like the commit-pair writer's pairs of
  rewrites. The check on its own train and dev prompts, next in the
  queue after the chosen-program SFT writer, tells whether it learned
  the design for the prompts it saw.

### Restart and report deadline (2026-12-10, before the runs it changes)

- **Stop.** Windows restarted at about 13:13 on 12-08, an hour into the
  chosen-program SFT writer's eval (two tasks done), and took WSL and the
  run down with it. Restarted 12-10 05:22; the collector resumes from the
  stored samples and trials, so no result is redone or lost.
- **Changed for the report deadline (the evening of 12-10), before any of
  these runs:**
  - The second editor's labels of the train programs ("Second editor on
    the commit point", part B) stop at 19:00 on 12-10 instead of after up
    to 14 hours. Programs are done one at a time with all three versions,
    so Q1 to Q3 are on fewer programs, all complete; the reading rules
    are unchanged.
  - Seeds 43 and 44 (the counterfactual, rule-pair, copy-pair,
    commit-pair and chosen-program writers) and the copy rule-pair writer
    are not run. Every comparison of those sections is reported for seed
    42 only, and says so.
  - Unchanged and in this order: the chosen-program SFT writer's eval and
    comparisons, the distilled writer's check, the helper hint (gate,
    then eval), the commit hint edited by Phi-4 (part A).

### Distilled writer on its own prompts: result (2026-12-10)

- **Samples** (07:48 to 08:31, the plain prompt, up to the initial
  checks; `commit_counterfactual.py designs`):

  | Writer | Samples with a commit point | Passing programs | Of them commit point |
  |---|---:|---:|---:|
  | Distilled, train tasks | 0 of 127 | 61 | 0 |
  | Distilled, dev tasks | 0 of 64 | 28 | 0 |
  | Commit-pair writer, train tasks | 1 of 128 | 73 | 1 |
  | Base writer, dev tasks | 0 of 64 | 30 | 0 |

- **Reading, by the rule fixed beforehand.** None on either: 40
  programs did not teach the design, not even for the 11 train tasks
  whose prompts it was fine-tuned on. Like the commit-pair writer, it did
  not learn the structure and fail to carry it over; it did not learn it.
  Its pass rate on the train tasks is 61 of 127 (48%), and on the dev
  tasks 28 of 64 against the base writer's 30.

### Commit hint with helpers: gate (2026-12-10)

- **Samples** (08:31 to 09:35; the base writer with the helper hint on
  the 16 train tasks, 16 samples each, up to the initial checks):
  256 of 256 have a commit point, and **25 pass** (10%), against 40 of
  256 with the first commit hint. None pass on 6 tasks (study_groups,
  bus_routes, seating_chart, trail_huts, ferry_decks, herb_drying),
  against 5 with the first hint; at most 5 on any task (garden_beds).
- **Gate fixed beforehand:** more than 40 passing and at least 90% with a
  commit point. The second part holds, the first does not, so **the
  gate fails** and the eval is skipped, as planned.
- **Reading.** Private helpers on the copy keep the design in every
  sample but make the programs less often correct, not more: building
  the composite from helpers did not fix the method that moves everything
  out of one container. The commit point's correctness cost stays a
  limit of the 7B writer.

### Second editor on the commit point: part A result (2026-12-10)

- **Eval** (run 20261210T173505Z-e67b04, 09:35 to 11:48, 166 steps, no
  infrastructure errors). Phi-4 edits the commit hint's stored eval
  programs (41 passing, on 5 tasks) with its reply settings, the 4 eval
  tasks' files from before c066f99.
- **Comparisons fixed beforehand** (`hist2_seed_pool.py`, paired task
  bootstrap; 5 tasks on programs that pass, 10 per writer sample):

  | Comparison, both edited by Phi-4 | On programs that pass | Per writer sample |
  |---|---|---|
  | P1. Commit hint − copy hint (primary) | **+0.64 (+0.01 to +1.20)** | +0.32 (+0.02 to +0.66) |
  | P2. Commit hint − base writer | +1.57 (+0.94 to +2.09) | +0.31 (−0.08 to +0.72) |
  | The 14B editor, commit − copy hint (for reference) | +1.10 (+0.45 to +1.70) | +0.40 (+0.03 to +0.83) |

  Means on programs that pass (5 tasks), Phi-4: base 0.28, copy hint
  1.21, commit hint 1.84 (14B: 0.26, 0.73, 1.83). With Phi-4 the whole
  sequence works on 44% of the commit hint's programs against 18% of the
  copy hint's (+26 points, +6 to +45).
- **Undo, when reached** (`reflect_mechanism.py`): Phi-4 adds it in 50 of
  60 trials on the commit hint's programs (14B: 54 of 62), 19 of 54 on
  the copy hint's (14B: 11 of 50) and 3 of 111 on the base writer's
  (14B: 0 of 116). Both hints' programs are all not nested with private
  state; the share line predicts 0.97 for both, and the commit hint gets
  2.12 with Phi-4, far above it, as with the 14B.
- **Reading, by the rule fixed beforehand.** P1's interval is above 0, so
  on the writer's own programs on new tasks the commit point helps an
  editor of another family too. The gain is smaller than with the 14B
  (+0.64 against +1.10) because Phi-4 gets further on the copy hint's
  programs (1.21 against 0.73), not less far on the commit hint's (1.84
  against 1.83). The lower end of P1's interval is close to 0. Part B,
  the same train programs, is below.

### Second editor on the commit point: part B result (2026-12-10)

- **Run** (`editor_counterfactual.py run`, 11:48 to 19:00, stopped by the
  report deadline, no infrastructure errors). Phi-4 edited the original,
  copy and commit versions of 52 of the 80 programs (15 tasks) on both
  sequences before the stop, 312 trials
  (`results/counterfactual/phi4_trials.jsonl`). Each program got all three
  versions before the next, so every program counted is complete.
- **Comparisons fixed beforehand** (`editor_counterfactual.py report`;
  mean changes before the first failure per program, bootstrap over 15
  tasks, exact sign test):

  | Comparison, Phi-4 | Difference | Programs better / worse / tied | Sign test |
  |---|---|---|---|
  | Q1. Commit − copy (primary) | **+0.38 (+0.22 to +0.58)** | 32 / 10 / 10 | p = 0.0009 |
  | Q2. Copy − original | +0.54 (+0.34 to +0.74) | 36 / 6 / 10 | p < 0.0001 |
  | Q3. Commit − original | +0.92 (+0.74 to +1.11) | 45 / 0 / 7 | p < 0.0001 |
  | The 14B on the same 52, commit − copy (for reference) | +0.75 (+0.52 to +0.95) | 39 / 3 / 10 | p < 0.0001 |

  | Version | Phi-4 mean | Undo works, when reached | 14B mean (same 52) | Undo works, when reached |
  |---|---:|---:|---:|---:|
  | original | 0.43 | 5 of 90 | 0.43 | 2 of 95 |
  | copy | 0.97 | 45 of 96 | 0.68 | 17 of 102 |
  | commit | 1.36 | 71 of 96 | 1.43 | 83 of 103 |

- **Where Phi-4 saves the state** (the save table, per public method that
  works on a copy, in cached answers with an undo method): on copy
  versions 59% after the checks and before the store, the place that
  works (14B on all 80: 20%), 41% before a check that raises (14B: 63%)
  and 0% after the store (14B: 17%); on commit versions 83% in the place
  that works (14B: 91%), 8% before a check that raises (7%), 9% after the
  store (2%).
- **Reading, by the rule fixed beforehand.** Q1's interval is above 0, so
  on the same programs the commit point helps an editor of another family
  too: the effect belongs to the code, not to the 14B editor. It is about
  half the 14B's gain (+0.38 against +0.75), for the reason seen in part
  A: Phi-4 already puts the save in the right place on the copy versions
  more often than the 14B (59% against 20%), so it gets further on them
  (0.97 against 0.68), while on the commit versions the two editors end up
  close (1.36 against 1.43). The commit point helps most the editor that
  finds the right place least often by itself. 52 of the 80 programs,
  because the run stopped at the deadline.

### SFT on the editor's chosen programs: result (2026-12-10, seed 42)

- **Training and eval.** 83 rows (29 distinct programs, 10 train tasks),
  32 steps, final loss 0.055. Eval run 20261210T132352Z-aec465 (started
  12-08 12:07, resumed after the restart, done 12-10 07:47), the 10 eval
  tasks with the plain prompt and the 14B editor.
- **Comparisons fixed beforehand** (`hist2_seed_pool.py`, paired task
  bootstrap; 8 tasks on programs that pass, 10 per writer sample):

  | Comparison | On programs that pass | Per writer sample |
  |---|---|---|
  | T1. Chosen − correctness-only SFT (primary) | **+0.28 (+0.08 to +0.54)** | +0.08 (+0.01 to +0.16) |
  | T2. D − chosen (seed 42) | −0.04 (−0.21 to +0.09) | −0.01 (−0.11 to +0.07) |
  | T3. Chosen − base | +0.30 (+0.10 to +0.53) | +0.07 (+0.01 to +0.12) |

  Means on programs that pass: base 0.33, correctness-only SFT 0.35, D
  0.59, chosen 0.63. The first change works in 45% of trials (base 33%,
  +12 points, +1 to +25), and the whole sequence in 7% (base 0%, +7, +2
  to +14).
- **Pass rate.** 52% of samples pass the initial checks: 11 points below
  the base writer (−29 to +5) and 10 above D (42%; −4 to +25).
- **Designs** (`design_classes.py`, passing eval programs): 25 of 67 copy
  (37%), 41 in place (61%), 1 log. D: 29 of 60 copy (48%); the
  correctness-only writer 17 of 71 (24%); base 0 of 92. Its in-place
  programs score 0.74 (D's 0.79, base 0.30).
- **Mechanism** (`reflect_mechanism.py`): 44% of its trials are on
  programs with no nesting and all state private, the most of any writer
  so far (D 31%, correctness-only 11%, base 0%), and none on not-nested
  programs with public state; undo works in 15 of 92 trials that reach
  it (D 12 of 89). The line fitted to the 17 writers before it predicts
  0.62 from that share; it gets 0.63.
- **Reading, by the rule fixed beforehand.** T1 is above 0 and T2 is near
  0: the editor's preferences work through which programs are imitated.
  Fine-tuning on the preferred programs alone gets all of D's gain at
  seed 42, with a pass rate between the base writer's and D's; the
  rejected programs, through the preference term, add nothing measurable.
  Seed 42 only (seeds 43 and 44 were dropped for the deadline, above).

## Findings so far

1. **No method changes how far the editor gets.** The five methods are
   within 0.12 changes of each other on 16 tasks (1.35 to 1.47), and every
   interval against the original writer includes 0.
2. **DPO on editing outcomes does no better than plain fine-tuning on the
   same programs.** The correctness-only writer and ours cannot be told
   apart on any measure, and their intervals are the narrowest of all
   (main measure +0.03, −0.05 to +0.10). With 160 pairs, which program the
   editor found easier to change adds nothing we can detect.
3. **Both small gains come from one task.** Per task, ours has 6 tasks up
   and 9 down, the correctness-only writer 8 up, 7 down and 1 the same.
   race_telemetry carries both averages (1.20 → 2.23 and 2.17 on 5
   programs); without it, the differences are about −0.05 and −0.01.
4. **Training on the writer's own passing programs makes it pass the
   initial tests more often**: +6 points for ours (+2 to +12) and +8 for
   the correctness-only writer (+1 to +15), which get the same boost
   without any preferences. The Radon writer's pairs also compare passing
   programs, with the same tasks and settings, yet it passes less often
   (−8 points against the original, −14 against ours), so the formula's
   preferences seem to work against the pass rate (one seed each).
5. **Training on the code-quality formula does not help either.** The
   Radon writer gets 1.35 changes against 1.43 (−0.08, −0.23 to +0.08).
   Its programs score only a little higher on Radon's own index (43.5
   against 42.6 out of 100), about as much as the maintainability prompt
   gives (43.6).
6. **No result depends on comments.** With comments and docstrings
   removed before the editor sees the code, no writer's main measure moves
   by more than 0.02. On the 52 programs that had any (32 of them from the
   maintainability prompt), the editor does about as well without them
   (−0.04, −0.26 to +0.19). dpo3 comments as rarely as the original writer
   (5 of 113 programs against 4 of 110), and only 14 of the 256 train
   programs have comments, so comments did not drive our pairs either.
7. **The learning rate matters, and too high a rate narrows the writer.**
   dpo2 lost program variety and collapsed on one task. dpo3 kept the
   variety (252 distinct programs among 256 eval samples, as many as the
   original); the correctness-only writer has a little less (234).
8. **Most editing failures are the editor running out of turns.** That is
   two thirds of the failed steps for dpo3 (337 of 507), mostly while a
   public check it can see still fails. That limits how much a
   better-structured program can show.
9. **The comparison can only see large effects.** With 16 tasks, the 95%
   interval of the main measure spans 0.2 to 0.3 changes, and the training
   signal is 160 pairs from 28 tasks.
10. **The labels are mostly the editor's randomness.** Within a task, the
    editor's randomness is 95% of the variance of a trial's score on the
    train tasks (89% on eval tasks), the program 4% (0% to 8%; eval 11%).
    A program's mean over its 6 trials measures its own part with a
    reliability of 0.18. The best program by one sequence gains +0.03 on
    the other (−0.04 to +0.10), and winners agree across sequences 58% of
    the time (47% to 68%). Turns used, edit size, reply length and the
    share of hidden tests passed are no better (program share 0% to 13%).
11. **There is little difference between programs to find.** The writer's
    programs are about 47 lines and have exactly the same functions and
    classes in 30 of 36 train tasks; the editor rewrites whole files. No
    static feature separates winners from losers (leave-one-task-out
    classifier 54%, 43% to 64%).
12. **dpo3 mostly memorized its pairs.** It ranks its training pairs 97%
    correctly but pairs it never saw 55% (47% to 63%; 63% on eval tasks,
    36% on dev tasks), with a tenth of the reward margin, and its programs
    moved on no feature. The Radon writer's programs did move, on the
    features its formula rewards (Radon MI +0.43 SD), so training follows
    labels that are consistent.
13. **A cooler editor does not make the labels depend on the program.**
    At temperature 0.2 the editor agrees with itself more on the same
    changes, but the program's share of the variance is 1% (0% to 16%)
    on the dev tasks, against 4% at 0.7, and the best program on one
    sequence gains nothing on the other.
14. **The 14B editor cannot patch code reliably.** Sending SEARCH/REPLACE
    edits instead of whole files halves how often it finishes a sequence
    (25% against 53% on the dev tasks): it sends too many edits at once,
    gets cut off, or quotes code that is not in the file yet. The program
    share stays at 1% (0% to 16%). Because the format failures dominate,
    this does not show whether an editor that patches well would make the
    program matter; it does rule out this editor with this format.
15. **Tasks built for design to matter do not make the 14B editor depend
    on the design.** On three pilot tasks with about 90-line programs whose
    bulk operations reuse the basic ones or repeat their logic, the editor
    applies a cross-cutting rule to every operation either way (about 85%
    of trials once edge-case tests are set aside) and fails undo for every
    program. Program share 0%.
16. **A weaker editor fails more, but not on particular programs.** With a
    7B editor the first change works 40% of the time instead of 72%; the
    program share is 7% (0% to 19%), as large a share depends on which
    changes come, and the best program on one sequence gains +0.03 on the
    other. A 3B editor almost never finishes a change.
17. **The editor uses a program's design only when asked to.** With
    hand-written programs for the same spec, the usual prompt makes the
    14B editor write undo its own way whether or not the program keeps a
    log of its operations. A prompt that asks it to build on the existing
    design makes it use the log on herd_paddocks: undo works 4 of 6 times
    for the log program and 0 of 6 for the plain one. It is one task and 12
    trials, and on sample_freezers the editor fails both programs anyway.
    On the writer's own dev programs the same prompt raises the program's
    share only from 4% to 7% (headroom +0.13): those programs all share
    one design.
18. **Programs that differ in design do not make the 14B editor depend on
    the program either.** Writer samples drawn with 8 design hints and
    edited with the same prompt give a program share of 2% (0% to 7%) and
    held-out headroom +0.02; no hint's programs beat their task's average
    with an interval clear of 0.
19. **Edit size is not a label.** The lines changed and the functions
    modified by a successful change do not carry over between sequences
    (train tasks: −0.005 log lines, −0.06 functions for the most economical
    program on the other sequence). The tokens the editor writes carry over
    by about 5%, because it sends whole files back: that rewards short
    programs, not design.
20. **An editor that works within the program's structure does not make
    the program matter.** Shown an outline and made to open code before
    changing it, the 14B editor gets fewer changes done on the same
    design-hinted programs (0.94 per sequence against 1.23) and fails as
    evenly across programs: program share 0% (0% to 4%), held-out headroom
    −0.01.
21. **The score barely depends on how readable a program is.** With every
    dev program obscured (no comments, docstrings or blank lines; private
    names, data attributes and locals renamed), the 14B editor gets 1.21
    changes per sequence against 1.25 (−0.04, −0.17 to +0.07), and the
    first change works as often. The writer's programs differ in
    readability far less than that, so on these tasks no change to the
    writer's names, comments or layout can show up in the score. This
    agrees with the comment ablation (finding 6).
22. **A 3B writer cannot feed the method.** It passes the initial tests
    with 10 of 120 dev programs (8%, against 55% for the 7B writer); 7 of
    the 8 dev tasks have at most one passing program, and the eighth
    gives no pair.
23. **Readability does not matter to the 7B editor either, and the
    program decides only single changes.** On obscured programs the 7B
    editor gets 0.53 changes per sequence against 0.50 (+0.03, −0.06 to
    +0.12). Taken one change at a time, 9 of the 72 first changes on the
    train tasks have a program share of 25% or more (stock_portfolio's undo
    100%: 4 programs always pass, 4 always fail), but 43 have none or no
    variance at all, and a task's other change rarely favours the same
    programs. A pair's label therefore reflects one change's edge case.
24. **Random label noise like ours hides a preference DPO otherwise learns.** The
    Radon writer, trained on its 160 pairs, prefers the higher-MI program
    in 79% (67% to 89%) of pairs from the eval tasks. With 15% of its pairs
    swapped at random, 75%; with 30%, as often as needed for labels to
    disagree with themselves as much as the editing labels do, 56% (39% to
    73%); with 50%, 40%. dpo3 gets 46% and the correctness-only writer 46%.
    The 8 dev tasks are too few to separate any of them. The writers'
    eval programs agree: Radon MI +0.43 base SDs (clean), +0.39 (15%),
    +0.06 (30%, −0.08 to +0.20) and +0.14 (50%, −0.09 to +0.52). The 30%
    writer passes the initial tests more often than the base (65% against
    58%, −0 to +14 points), like the writers trained on passing programs
    without a usable preference (finding 4).
25. **Noise of our labels' kind does not stop DPO given every pair.**
    Ranked by Radon MI plus noise drawn once per program, at our editing
    scores' reliability (0.18), the Radon writer's 160 matched pairs
    carry the preference over to the eval tasks for one seed (71%, 54% to
    86%) and not for another (58%, 42% to 73%). At 0.47, what 8 change
    sequences per task would give, 74%; at 0.80, 81%. With all 627 pairs at
    0.18, 81% (66% to 92%), as with true labels, although 31% of those
    pairs prefer the lower-MI program. Per-program noise never contradicts
    itself, and over every pair of every program what the pairs share is
    the signal. So 160 pairs were too few to count on, and the null result
    of dpo3 did not yet show that the editing labels point nowhere.
26. **The editing labels point nowhere that carries over, even with every
    pair.** dpo_all, trained with dpo3's settings on all 634 unequal pairs
    of mean editing scores on the train tasks (scorer rule `aggregate`),
    fits them more tightly than the control's writer fits its 627 (loss
    0.33 against 0.59). On the base writer's held-out editing pairs, paired
    the same way, it ranks 54% (49% to 61%) of 298 eval-task pairs and 47%
    (29% to 66%) of 98 dev-task pairs right; the base model's own
    log-probability ranks 56% and 57%, dpo3 52% and 37%. The control's
    writer, scored on its own held-out programs against MI plus noise as
    unreliable as these labels (0.42 on eval tasks, 0.18 to 0.20 on train
    and dev), ranks 65% (58% to 71%) and 60% (51% to 67%), so a writer that
    had learned the editing signal as well would show it. With matched
    noise and pair count, DPO learns the formula's preference and not the
    editing labels'. The main measure agrees: on 14 eval tasks the editor
    gets no further on dpo_all's programs than on the base writer's
    (−0.00, −0.11 to +0.12) or dpo3's (−0.03, −0.19 to +0.09). It costs 13
    points of pass rate against the base writer and 20 against dpo3, and
    no sample passes on two tasks.
27. **Where the program decides the outcome, the method works, at a cost
    in correctness.** On the history suite, built so that undo is easy for
    some designs and not others, and with training samples that differ in
    design, DPO+NLL on 83 editing-outcome pairs gives a writer whose
    held-out programs the editor gets further on. The gain is +0.24
    changes before the first failure against the base writer (+0.10 to
    +0.39). The correctness-only control, trained on the same programs
    with the same settings, gains nothing (+0.02), and D beats it by +0.22
    (+0.07 to +0.40). Plain DPO didn't move the writer, and adding the NLL
    term was needed. The cost is initial correctness: −22 points against
    the base writer and −11 against the control. Per sample, counting
    failing samples as 0, D's gain is +0.05 (−0.04 to +0.15). The
    mechanism isn't the copy design as our classifier sees it.
28. **The history-suite gain replicates with a second training seed, and
    its size depends on the seed.** D trained with seed 43 gains +0.43
    (+0.20 to +0.66) against the base writer and +0.41 (+0.18 to +0.66)
    against the control on the same 9 tasks, nearly twice seed 42's gain
    (difference +0.18, +0.04 to +0.32). Its pass rate is the control's (11
    points below base), so seed 42's extra correctness loss was not
    systematic. With seed 43, the per-sample gain is clear too (+0.19,
    +0.05 to +0.36).
29. **The prompt the training samples were drawn with does at least as
    well as training on programs that pass, but only through the copy
    design and at a large cost in correctness.** On all 10 eval tasks, the
    base writer shown the worked example at eval time gains +0.56 (+0.37 to
    +0.75) against the plain base writer. Seed 43 of D matches it (−0.03,
    −0.38 to +0.35) and seed 42 falls below it (−0.33, −0.62 to −0.00). But
    every passing prompted program is a copy design, 81% of its samples
    fail the initial checks, and per sample it gains nothing (0.14 against
    0.17). Per sample, seed 43 beats it (+0.23, +0.05 to +0.43). D's gain
    comes mostly from in-place programs that score above the base writer's
    in-place programs within tasks (+0.47 and +0.60), as high as the
    prompted copy programs; the prompt doesn't produce these.
30. **Told about the later changes, the writer implements them at once.**
    Asked not to implement them yet but to make them easy to add, 13 of 14
    passing foresight programs on the history suite's dev tasks implement
    at least one of them, and half as many samples pass the initial checks
    as plain ones. The gate fails. Both fallbacks (final version first,
    then pared down by the writer or by code) fail too: the pared programs
    score −0.06 against plain, even when they keep the undo log. No
    foresight writer is trained.
31. **A third training seed confirms the gain and the in-place programs,
    but not a per-sample gain over the prompt.** Seed 44, with its
    comparisons fixed before the run, gains +0.45 (+0.23 to +0.69) against
    the base writer and +0.41 against the control, and its in-place
    programs score +0.55 (+0.18 to +0.96) above the base writer's. Against
    the prompted writer it is −0.19 (−0.41 to −0.01) on programs that pass
    and +0.17 (−0.02 to +0.40) per sample. Over three seeds: +0.24, +0.43
    and +0.45 against base; −0.33, −0.03 and −0.19 against the prompt; per
    sample against the prompt +0.09, +0.23 and +0.17. Averaged over the
    three seeds per task (computed after the results): −0.30 (−0.52 to
    −0.09) against the prompt on programs that pass, +0.16 (+0.01 to
    +0.34) per sample.
32. **A second round on D's own plain-prompt samples gets closest to the
    prompt but does not pass it.** With 171 pairs from D's samples drawn
    without the example, the milder setting (the first round's setting
    broke correctness) gains +0.56 (+0.34 to +0.77) against the base
    writer, the most of any writer, and the whole sequence works on 11% of
    its programs. Against the prompted writer it is −0.08 (−0.37 to +0.17)
    on programs that pass and +0.17 (−0.02 to +0.36) per sample. Against
    D seed 42, its start, +0.36 (+0.18 to +0.58), but against seeds 43 and
    44 the intervals reach 0. Only 35% of its samples pass, and it fell
    short of the dev rule (10 passing programs, the rule asks for 20).
33. **With three seeds, the second round adds to D and beats the prompt per
    sample, in tests fixed beforehand.** Averaged over each group's three
    seeds, the second round − D is +0.20 (+0.01 to +0.43) on programs that
    pass. Against the prompted writer, it is level on programs that pass
    (−0.11, −0.35 to +0.09) and ahead per sample (+0.18, +0.02 to +0.35);
    seeds 43 and 44 are each ahead per sample with intervals that exclude
    0. The per-sample gain comes from the pass rate (38% against 19%), not
    from better programs.
34. **A prompted control with twice the samples changes little, but makes
    the per-sample gain borderline.** With 32 samples per task, the
    prompted writer passes as often (20%) and scores about the same (0.82
    against 0.84; per sample 0.15 against 0.14). Every comparison moves by
    0.03 or less. Over seeds, the second round is −0.08 (−0.39 to +0.22)
    against it on programs that pass and +0.17 (+0.00 to +0.34) per
    sample, so the per-sample lead keeps its size but its interval now
    starts at 0.
35. **Three training seeds of our writer on the original testbed: still no
    gain.** Seeds 42, 2 and 3 give +0.02, +0.06 and +0.00 changes before
    the first failure against the base writer, each interval including 0;
    over the three seeds +0.03 (−0.06 to +0.14). Every seed passes the
    initial checks 4 to 6 points more often. The correctness-only writer's
    seeds give +0.05, +0.10 and −0.01 (+0.04 over seeds, −0.07 to +0.18),
    and over three seeds each it and our writer still cannot be told apart
    (+0.03, −0.03 to +0.08). The Radon writer's seeds give −0.08, +0.00
    and −0.08 on programs that pass (−0.04 over seeds, −0.13 to +0.04), but
    per writer sample every seed does worse than the base writer (−0.19
    over seeds, −0.37 to −0.06), because fewer of its samples pass.
36. **The history-suite gain holds with an editor from outside the
    writer's family.** Phi-4 (Microsoft) was not used for any training,
    pair or choice. In tests fixed beforehand, it gets further on the
    trained writers' programs than on the base writer's:
    - second round over seeds: +0.68 (+0.40 to +1.06), against +0.54 with
      the 14B editor;
    - D: +0.28 (+0.20 to +0.37), against +0.34.

    Each of the six trained writers' intervals excludes 0. Against the
    prompted writer, nothing changes on programs that pass (+0.01, −0.42 to
    +0.42). Per sample the lead is about the same size (+0.14), but its
    interval includes 0 (−0.07 to +0.32), so it is not confirmed. The two
    editors agree on which programs are easy (within-task correlation
    0.45), within each design class too. The first editor tried,
    DeepSeek-Coder-V2-Lite, was too weak for the testbed (12% of first
    changes against the 23% rule). Phi-4 needed three settings for how its
    replies are read, the same for every writer.
37. **The history-suite gain replicates on fresh collections, at about
    half D's size.** D's recipe on two new draws of D's train collection
    (new programs and new editing trials, nothing chosen again):
    - f16 gains +0.12 (+0.04 to +0.22) over the base writer, and f32
      +0.16 (+0.06 to +0.28), so the gain is not one collection's luck.
    - Both fall below D seed 42 (−0.13 and −0.15), and over seeds and
      draws they trail D by 0.25 (0.12 to 0.40).
    - Per sample they gain nothing (+0.02, −0.07 to +0.13), because they
      pass the initial checks less often (39% and 42% against 58%).

    D's lead comes from its in-place programs (+0.47 to +0.60 above the
    base writer's, against +0.10 and +0.19 for the fresh writers). So what
    made them easy to change came from the original collection's pairs,
    and the fresh writers' gain is the cleaner estimate of what the recipe
    gives. Noah's +0.05 on the cluster is below both draws but in the same
    direction.
38. **More pairs make the gain steadier, not larger.** D's recipe on the
    pairs of all three collections (319 pairs, almost four times D's),
    with three seeds, in tests fixed beforehand:
    - It gains +0.17 (+0.12 to +0.22) over the base writer. Each seed's
      interval is above 0, and the seeds agree (+0.17 to +0.19, against
      +0.24 to +0.45 for D's).
    - It gains no more than the fresh writers (+0.03, −0.03 to +0.12) and
      less than D (−0.19, −0.39 to −0.01).
    - Per sample it gains nothing (+0.02, −0.09 to +0.13): its samples
      pass the initial checks 32% to 42% of the time, against 58%.

    So the recipe reliably gives a gain of about 0.15 on programs that
    pass. D's larger gain came from its own collection, and perhaps from
    choosing the recipe on it. The writers copy less than D (21% to 27% of
    passing programs), and their gain comes from in-place programs that
    the editor finds easier to change than the base writer's.
39. **Correctness pairs bring the pass rate back and take the gain with
    them.** Adding 120 pairs of a passing over a failing program of the
    same task to the 319 editing pairs, with three seeds, in tests fixed
    beforehand:
    - Per sample, the primary test, nothing is gained over the base writer
      (+0.00, −0.08 to +0.08).
    - On programs that pass the gain shrinks to +0.06 (+0.01 to +0.11),
      from +0.17 without them.
    - Two seeds pass the initial checks about as often as the base writer
      (56% and 54% against 58%), and no seed writes a single copy program.

    Every history-suite writer so far trades pass rate for ease of change,
    and correctness pairs move along that trade-off instead of escaping it.
40. **Undo fails when a composite method is built from the class's other
    state-changing methods.** Over every history-suite writer, undo works
    in 2 of 631 trials on programs whose composite methods call another
    public state-changing method, against 213 of 920 otherwise. Three
    probes edit programs in one respect, fixed beforehand:
    - Routing the composite's calls through private copies of the methods
      changes nothing (0 and 0 of 30).
    - Making the state attributes private changes little (1 and 3 of 28).
    - Pasting the called methods' code into the composite gives undo on
      10 of 26 programs, against 0 of 26 (+0.38, +0.10 to +0.58, sign
      test p = 0.002).

    The editor saves the whole state once in each method that holds
    state-changing code, which works only when each public method does its
    own work. This is why the trained writer's "copy" programs edit worse:
    74% of them are built this way, against 32% of its in-place ones.
41. **The pipeline does not find the design by itself.** With a worked
    example written by the editor's own model instead of us (it could not
    name undo), the train samples hold no copy designs (0 of 116), and D's
    recipe on their 97 pairs gives nothing over the base writer: +0.01
    (−0.07 to +0.10) on programs that pass over three seeds, in the test
    fixed beforehand, and −0.36 below D. Its programs nest as often as the
    base writer's, and the share of not-nested private programs predicts
    its scores, as for the 17 writers before it (post hoc). The history
    suite's gains need a person to choose the design the samples are drawn
    with.
42. **The editor rewards a structure, and finding 40's properties are
    markers of it.** The same 80 train programs rewritten by code, one
    property at a time, and edited with the same seeds: inlining and
    private state change nothing (+0.01, −0.06 to +0.08); copy-on-write
    helps (+0.26, +0.11 to +0.43); storing the copy through one private
    method, called last, gives undo in 121 of 156 trials against 2 of 142
    (+0.98, +0.79 to +1.13; +0.72 over copy-on-write, the test fixed
    beforehand). The editor then saves the state in the one place that
    works (91% of methods, against 20%). Named `_set_state` instead of
    `_commit`, the method keeps 89% of the gain (−0.07, −0.18 to +0.03):
    the structure, not the word.
43. **Pairs of rewrites teach the surface, not the structure.** D's recipe
    on pairs of the same program's versions: inlined and private +0.01,
    copy-on-write +0.04, commit point +0.20 (+0.02 to +0.40, seed 42) over
    the base writer. The commit-pair writer writes a commit point in 1 of
    its 128 samples on its own training prompts and in none of 160 on the
    eval tasks; it learned `copy.deepcopy` in getters, as D did. The
    rule-paired writer learned underscores, and its programs edit no
    better.
44. **A worked example carries the structure to new tasks.** Shown the
    copy example with its store changed to `self._commit(new)`, the base
    writer puts a commit point in all 160 eval samples; the editor adds
    undo in 54 of 62 trials, and on 5 tasks gets 1.83 changes against the
    copy example's 0.73 (+1.10, +0.45 to +1.70). But on the other 5 tasks
    no sample passes: the writer gets wrong the method that moves
    everything out of one container, when it must write it in one piece
    on the copy.
45. **The design does not move from the prompt into the weights.**
    Fine-tuned on 40 of its own commit-point programs written with the
    hint, the writer writes a commit point in none of 158 eval samples
    without it, and in none of 127 on the train tasks whose prompts it was
    trained on; it gains nothing over the base writer (+0.07, −0.02 to
    +0.16, on programs that pass; 0.00 per sample) and passes 12 points
    less often. With finding 43, neither its own programs nor pairs of
    rewrites taught the structure at this scale; only the worked example
    in the prompt carries it.
46. **Imitating the editor's choices is enough.** Fine-tuned only on the
    programs the editor preferred in D's 83 pairs, with the
    correctness-only writer's recipe and number of rows, the writer gets
    +0.28 (+0.08 to +0.54) over that writer on programs that pass and
    +0.08 (+0.01 to +0.16) per sample, in the test fixed beforehand. D,
    which also sees the rejected programs through the preference term,
    gets no more (−0.04, −0.21 to +0.09). Its programs are the least
    nested and most private of any writer (44% of trials), the share line
    predicts its score (0.62 against 0.63), and it passes the initial
    checks 10 points more often than D. Seed 42 only. With finding 2, the
    preference signal is in which programs the editor picks, not in the
    contrast with the ones it rejects.
47. **The commit point helps an editor of another family too.** With
    Phi-4 (Microsoft) as the editor, the commit versions of the same train
    programs beat the copy versions by +0.38 (+0.22 to +0.58; 32 programs
    better, 10 worse, 52 programs), and the commit hint's eval programs
    beat the copy hint's by +0.64 (+0.01 to +1.20), both in tests fixed
    beforehand. Both gains are smaller than the 14B's (+0.75 and +1.10)
    because Phi-4 more often saves the state in the right place without
    the commit point (59% of methods on the copy versions, against 20%);
    with it, the two editors do about equally well. So the effect belongs
    to the code, and it is largest for the editor that needs the help
    most.

- **Testbed (the main question):** the diagnostics say the current tasks
  cannot show an effect, because the editor's randomness swamps the
  differences between programs. Do we build a pilot of a few bigger dev
  tasks (a few hundred lines, design left open, changes that cut across
  it), and go ahead only if the diagnostics show a program share well
  above 4% (say 25%) and headroom above 0.3? Or do we write up the current
  results as a well-explained negative result? The editor-temperature
  probe says a setting alone does not help, and the patch-editor probe
  says the 14B editor cannot work with search-and-replace edits, so a
  pilot would need a stronger editor or a coarser edit format (one
  function at a time). The
  wallet pilot in `docs/wallet_pair_pilot/` (two hand-written designs, no
  usable pair) proposes concrete test checks for such a pilot.
- **Seeds and training settings:** the proposal asks for several seeds
  for our writer. On the original testbed, dpo3 has seeds 42, 2 and 3
  and sft and radon seeds 42, 2 and 3 (finding 35).
  On the history
  suite, D and the second round have three seeds
  each (findings 28, 31 and 33).
- **Protocol:** these results use the collection store's protocol: selected
  passing programs, at most 8 per task. `harness/docs/evaluation.md`
  describes a different one (one unselected first attempt per task and
  seed), which has not been run. We should agree which one the final report
  uses.
- **Task list:** items still open in `Task_list.md` include how often old
  behaviour breaks, the cost summary, comment density and the size-matched
  check.
- **Hard tasks:** library_catalog stays a hard dev task (6 of 16 samples
  pass), and job_board and clinic_appointments got worse with each
  redesign, so they were restored. Keep them, or drop them?
- **Windows Update:** a WSL update restarted WSL in the middle of the dpo3
  eval run. The run resumed from the store, but long runs on Windows can
  be interrupted this way.

## Where things are

| What | Where |
|---|---|
| Results pages | `harness/results/` |
| Figures | `harness/results/figures/` (PNG and SVG), made by `scripts/report_figures.py` from the store and the saved implicit-reward files: the five methods, the variance split, the label-noise control, the held-out editing pairs |
| Every preference pair | `harness/data/`: `train-v1` (the training pairs of dpo3 and the baselines), `pairs-karin-v1` (every collection's pairs, one file per config), `label-noise-v1` (the label-noise control), `editing-all-v1` (every editing pair), `history-v1` (every history-suite training file); see `harness/data/README.md` |
| Why some programs take undo and others don't | `harness/results/undo_mechanism.md`; `scripts/nesting_probe.py` (observational split; nesting, privacy and inline probes) and `scripts/undo_designs.py` (the editor's undo designs); variants, trials and edited programs in `harness/results/nesting_probe/`, `privacy_probe/` and `inline_probe/` |
| A design the pipeline finds itself | `harness/results/hist2_reflect.md`; `scripts/reflect_example.py` (the hint and dev gate), `scripts/reflect_mechanism.py`; prompt, answers, hint and per-seed reports in `harness/results/reflect/`; pairs `harness/data/history-v1/hist2_dpo_reflect.jsonl` |
| One program, several designs (counterfactual labels) | `scripts/counterfactual_pairs.py` (inlined and private), `scripts/copy_counterfactual.py` (copy-on-write), `scripts/commit_counterfactual.py` (one commit point; also the save table, the commit pairs and the design check `designs`); every version, manifest and trial in `harness/results/counterfactual/` (its README); figure `harness/results/figures/counterfactual_versions.png` (`scripts/counterfactual_figure.py`); `scripts/train_undo_by_hint.py`, `scripts/state_container_observe.py` (post hoc); pairs `harness/data/history-v1/hist2_cf*`, `hist2_cow*`, `hist2_commit*`; configs `rtx5070_hist2_*_hist2_cf*.yaml`, `_hist2_cow*.yaml`, `_hist2_commit*.yaml`, `_hinted_commit*.yaml`, `_hist2_distill.yaml`, `rtx5070_hist2_train_*commit.yaml`; eval-task results `harness/results/commit_point_eval.md`; second editor `scripts/editor_counterfactual.py`, `rtx5070_hist_train_hints2_phi4.yaml` |
| Task documentation and every task fix | `harness/tasks/FAMILIES.md` |
| Decisions that differ from the proposal | README, "Changes from the proposal" |
| Training, export and baselines | README, "DPO training", "Serving the trained writer", "Static-ranking baseline", "Correctness-only baseline" |
| Configs | `harness/configs/rtx5070_*.yaml` (`_pc` dev, `_train`, `_eval`, and one per writer) |
| Summaries and comparisons | `scripts/eval_summary.py`, `scripts/eval_compare.py`, `scripts/ablation_compare.py` (comment ablation) |
| Diagnostics | `scripts/diagnostics.py`, `scripts/implicit_reward.py`, `scripts/winner_features.py`; `harness/results/diagnostics.md` (also the editor-temperature, patch-editor, editor-size and design probes and the pilot) |
| Patch editor | `harness/src/harness/models/patch.py`, `harness/prompts/editor_patch_v1.md`, `harness/configs/rtx5070_pc_editor_patch.yaml` |
| Design probe | `scripts/design_probe.py`, `harness/results/design_probe/` (hand-written programs and trials), `harness/prompts/editor_v3.md`, `harness/configs/rtx5070_pilot_editor_v3.yaml`, `harness/configs/rtx5070_pc_editor_v3.yaml` |
| Design hints and edit size | `writer.design_hints`, `harness/configs/rtx5070_pc_hints.yaml`, `scripts/hint_summary.py`, `scripts/edit_carryover.py` |
| Outline editor | `harness/src/harness/models/outline.py`, `harness/prompts/editor_outline.md`, `harness/configs/rtx5070_pc_outline.yaml` (dev probe), `rtx5070_train_outline.yaml`, `rtx5070_eval_outline.yaml` |
| Readability control | `editor.view_transform: obscure` (`harness/src/harness/collection/view.py`), `scripts/obscure_check.py`, `harness/configs/rtx5070_pc_obscure.yaml`; results in `harness/results/diagnostics.md` |
| Writer-size probe | `harness/configs/rtx5070_pc_writer_3b.yaml`; results in `harness/results/diagnostics.md` |
| Readability control, 7B editor | `harness/configs/rtx5070_pc_editor_7b_obscure.yaml`; results in `harness/results/diagnostics.md` |
| Single-change program effects | `scripts/step_effects.py`; results in `harness/results/diagnostics.md` |
| Label-noise control | `scripts/flip_pairs.py`, `scripts/static_ranking.py --score-noise`, `scripts/implicit_reward.py`; results in `harness/results/diagnostics.md` |
| All-pairs editing writer | scorer rule `aggregate` (`harness/src/harness/collection/scorer.py`), `scripts/noise_ceiling.py`, `harness/configs/rtx5070_train_aggregate.yaml`, `rtx5070_dev_aggregate.yaml`, `rtx5070_eval_aggregate.yaml`, `rtx5070_eval_dpo_all.yaml`, `rtx5070_eval_radon_rel18_all.yaml` |
| History suite | `harness/tasks/HISTORY_SUITE.md`, configs `rtx5070_hist*`, `train_dpo.py --nll-weight`, `scripts/design_classes.py`, `scripts/hist2_design_within.py`, `scripts/hist2_seed_pool.py`; results in `harness/results/hist2_eval.md`, `hist2_second_editor.md` (Phi-4) and `hist2_fresh.md` (fresh collections and all three together; configs `rtx5070_hist_train_hints2_f16.yaml`, `_f32.yaml`, `rtx5070_hist2_*_hist2_rpo_d_f16.yaml`, `_f32.yaml`, `_all3*.yaml`; correctness pairs `scripts/correctness_pairs.py`, configs `rtx5070_hist2_*_hist2_rpo_d_all3c*.yaml`) (second round: configs `rtx5070_hist_train_round2.yaml`, `rtx5070_hist2_train_round2_aggregate.yaml`, `rtx5070_hist2_*_hist2_r2*.yaml`) |
| Controlled wallet pilot | `docs/wallet_pair_pilot/` |
| Task checklist | `Task_list.md` |
