# Training a Code Writer on Later-Edit Outcomes: A Controlled Study

CMSC673 capstone, final report (2026-12-10).

## Abstract

We asked whether a code-writing model trained on how well a fixed editing
model can later change its programs learns to write code that is easier
to change. We built 60 Python task families with sequences of change
requests and hidden tests, sampled programs from Qwen2.5-Coder-7B, had a
frozen Qwen2.5-Coder-14B editor apply the changes, turned the outcomes
into preference pairs and trained the writer with DPO (QLoRA, one 12 GB
GPU). On 16 held-out families, neither our writer nor four controls (the
original writer, a maintainability prompt, DPO on Radon maintainability
rankings, fine-tuning on correct programs) changes how many changes the
editor completes before its first failure: all five lie within 0.12 of
each other, and over three seeds ours gives +0.03 (−0.06 to +0.14).
Diagnostics explain why: 95% of the variance of a trial's score is the
editor's randomness. A label-noise control shows that noise of this size
would not by itself stop DPO, yet every pair of our editing labels
teaches nothing that carries over to held-out tasks.

We then built 30 task families where the program's design decides whether
undo can be added, and sampled training programs that differ in design,
most of them shown a worked example of one design (the "copy design").
There, DPO with the chosen program's likelihood added gives a writer whose
held-out programs the editor changes further, with all three seeds: +0.24,
+0.43 and +0.45 changes against the original writer, and +0.22, +0.41 and
+0.41 against fine-tuning on the same programs, at a cost of 11 to 22
points of initial correctness. Fine-tuning only on the programs the editor
preferred does as well (+0.28 over the unselected programs, one seed), so
the signal is in which programs the editor picks. The original writer shown the example at
eval time does at least as well on programs that pass, but 81% of its
samples fail. A second training round on the writer's own samples gains
+0.56 to +0.64: level with the prompt on programs that pass, and ahead per
sample (+0.18, +0.02 to +0.35; borderline against a control with twice the
samples). An editor from another model family (Phi-4) confirms the gains
over the original writer (+0.68 and +0.28 over three seeds). Fresh train
collections give about half the first round's gain (+0.12 and +0.16;
+0.17 on all three together), and adding correctness pairs restores the
pass rate but shrinks the gain to +0.06. When the editor's own model
writes the worked example instead of us, it describes no usable design and
the trained writer gains nothing (+0.01, −0.07 to +0.10, three seeds), so
the gains need a person to choose the design.

To find what the editor rewards, we rewrote the same 80 train programs one
design property at a time and had the editor change every version with
the same seed. The properties that went with success are markers:
inlining and private state change nothing (+0.01 changes). Making every
change on a copy helps (+0.26). Storing that copy through one private
method, called last, takes undo from 2 of 142 trials to 121 of 156
(+0.98). Renamed `_set_state`, the method keeps 89% of that gain, so the
structure does the work, not the word. Training on pairs of these rewrites
does not teach the structure (1 of 128 samples, even on the training
prompts), nor does fine-tuning on 40 of the writer's own programs with it
(0 of 158, and 0 of 127 on its training prompts), but a worked example with it does: on held-out tasks the editor
then adds undo in 54 of 62 trials and gets 1.83 changes before the first
failure, against 0.73 with our first example (+1.10, +0.45 to +1.70).
With Phi-4 as the editor, the commit point helps too, on the same programs
(+0.38, +0.22 to +0.58) and on held-out tasks (+0.64, +0.01 to +1.20), so
the effect belongs to the code, not to one editor. The
cost is correctness: on half the held-out tasks none of those programs
passes. We release the pipeline, tasks, every preference pair, the
rewritten programs and every trial, the diagnostics and the controls.

## 1. Introduction

Code that passes today's tests can still be hard to change tomorrow.
Agent-written code is measurably harder for later agents to build on
(CodeThread reports resolve-rate drops of up to 13.1 points; SlopCodeBench
finds structural erosion in 77% of trajectories), and static
maintainability metrics explain these differences only in part. A natural
response is to train the writer on the outcome that matters: how well a
later editor manages to change its code. CodeRhapsody proposes this but
reports no experiment. We implement it under controlled conditions.

Our research question: does training a code writer with preferences from
later-edit outcomes make it produce code that a fixed editor can change
more reliably, compared with training on initial correctness alone or on
a static quality score?

Contributions:

1. A rerunnable pipeline (task registry, sandboxed execution, a turn-based
   editor, a scorer with ties and consistency rules, DPO training and an
   evaluation that serves the trained writer exactly like the original),
   with component tests and CI.
2. 60 reviewed task families (36 train, 8 dev, 16 eval) with change
   sequences of nine kinds, two of which appear only in eval.
3. The controlled comparison of five writers on the 16 eval tasks, with
   paired task-bootstrap intervals and a comment ablation.
4. Diagnostics that measure, before any training, whether a testbed's
   editing outcomes can carry a learnable signal (variance components,
   held-out headroom, cross-sequence stability), and eight probes of
   editor, task and writer variants against them.
5. A label-noise control that separates "the labels are too noisy" from
   "the labels have no shared direction", using a known learnable signal
   (Radon MI) degraded to the editing labels' reliability.
6. A second testbed (30 families) where the program's design decides
   later changes. On it, a writer trained with DPO plus an NLL term on
   editing outcomes beats both the original writer and a matched
   correctness-only control on held-out tasks, with three training seeds,
   at a measured cost in initial correctness. The gain holds with a second
   editor from another model family, and on two fresh train collections at
   about half the size, steadily over three seeds when all three
   collections are pooled. Fine-tuning only on the programs the editor
   preferred gets the same gain at one seed.
7. Controlled rewrites of the same train programs, one design property at
   a time, that find the structure the editor rewards and test whether
   pairs, the writer's own programs or a worked example teach it. The
   structure's effect holds with a second editor from another family.

## 2. Related work

MaintainBench and MaintainCoder (Wang et al., 2025) evaluate and improve
generation under changing requirements through an orchestrated workflow;
CodeThread (Patel et al., 2026) holds the follow-on task fixed while
varying who wrote the base code; SWE-CI (Chen et al., 2026) evaluates
maintenance over continuous-integration cycles; SlopCodeBench (Orlanski
et al., 2026) measures quality decay as agents extend their own code.
These establish that later-modification performance can be measured. ReaL
(Yao et al., 2025) trains for quality with program-analysis feedback, and
Sivapiran and Uddin (2026) compare DPO and BoNBoN alignment for functional
and non-functional quality, which motivates our static-ranking and
correctness-only controls. CodeRhapsody (Cox, 2026) proposes training on
maintenance trajectories; our contribution is a controlled implementation
and evaluation of that idea, including what it takes for such labels to be
learnable. We train with DPO (Rafailov et al., 2023) on QLoRA adapters
(Dettmers et al., 2023). Our DPO+NLL loss (§7.2) follows Pang et al.
(2024), who add the chosen response's negative log-likelihood to DPO
because plain DPO can lower the likelihood of both responses.

## 3. Setup

### 3.1 Tasks

Each task family has an initial specification with public and hidden
initial tests, and two sequences of later change requests, each change
with its own public checks and hidden tests for the new feature and for
earlier behaviour. Change kinds: validation rule, state flag, atomic
operation, undo, derived value, grouping, query, configuration and
concurrency control; the last two occur only in eval sequences. Train and
dev sequences have 2 changes, eval sequences 3. Every task passes
`validate-tasks`: the reference solution passes and planted bugs fail,
for the initial version and after each change. Task design, fixes and
the splits are documented in `harness/tasks/FAMILIES.md`.

### 3.2 Models and serving

- **Writer:** Qwen2.5-Coder-7B-Instruct, the official Q4_K_M GGUF, served
  by Ollama with an 8,192-token context; temperature 0.4 (chosen on dev),
  16 samples per task.
- **Editor:** Qwen2.5-Coder-14B-Instruct, Q4, same server, temperature
  0.7, never trained. A turn loop: per change it sees the whole current
  program, the request, summaries of its latest turns and the output of
  the public checks it last ran, and replies with complete new files and
  either RUN_CHECKS or DONE; at most 8 turns, 32,000 tokens and 600 s per
  change. It never sees hidden tests. §7.6 repeats the history-suite
  eval with a second editor, Phi-4, and §7.10 the commit-point tests.
- **Hardware:** one RTX 5070 (12 GB) under WSL2; sandboxed execution in
  Docker (1 CPU, 512 MB, no network, 60 s).
- **Serving a trained writer:** the LoRA adapter is merged into the f16
  weights, converted to GGUF and quantized with the official file's
  per-tensor types. Applied to the untrained model, this route reproduces
  the official GGUF byte for byte, so differences between writers come
  from training, not conversion.

### 3.3 Scoring and preference pairs

A trial is one run of the editor through one change sequence on one
program, from a fresh copy. Its score is the number of consecutive
changes completed before the first failure; a change fails if a hidden
test of the new feature or of earlier behaviour fails or the editor runs
out of budget. Each passing, distinct program (at most 8 per task, in
sample order) gets 2 sequences × 3 repetitions; its score per sequence is
the mean over repetitions.

Two programs of a task form a pair under weak dominance (at least as good
on both sequences, better on one) when the winner is ahead by at least 2
changes in total; ties and inconsistent comparisons give no pair; at most
8 pairs per task, by margin. These settings were frozen on the dev tasks
before collecting training data.

The train collection drew 576 samples on 36 tasks: 177 failed the initial
tests, 46 were duplicates and 97 exceeded the 8-program cap, leaving 256
programs and 2,679 editing steps (72 GPU-hours of editing). They gave 821
comparisons and 229 pairs from 31 tasks (tie rate 0.19). Keeping pairs
whose winner wins in at least 2 of the 3 repetitions (182) and dropping
pairs whose programs differ only in strings, docstrings, local names and
annotations gives the training set: **160 pairs from 28 tasks**.

### 3.4 Training

Our own DPO loop (TRL's trainer exceeded 12 GB because it materializes
full-vocabulary logits): QLoRA with 4-bit NF4 weights, LoRA rank 16
(alpha 32, dropout 0.05) on every linear layer, beta 0.1, 2 epochs, 8
pairs per optimizer step, maximum length 3,200 tokens, seed 42; about 25
minutes and 8.3 GB per run. The learning rate was chosen on the dev tasks
between two runs (dpo2 and dpo3); dpo3 (2e-5) is our writer.

### 3.5 Methods compared

1. **Original writer.**
2. **Maintainability prompt:** the original writer, instructed to write
   clean, maintainable code.
3. **Ours (dpo3):** DPO on the 160 editing-outcome pairs.
4. **Static ranking (Radon):** DPO with dpo3's settings on 160 pairs of
   the same programs ranked by Radon Maintainability Index, matched per
   task to our pairs.
5. **Correctness-only (SFT):** supervised fine-tuning with dpo3's
   settings on the 201 passing programs our pairs were drawn from, without
   preferences.

All five are scored on the 16 eval tasks with the same editor, budget and
selection. Intervals resample the tasks with replacement, keeping each
task's pair of results together (paired task bootstrap, 20,000
resamples).

## 4. Results

### 4.1 Main comparison

| Method | Changes before first failure (of 3) | First change works | Whole sequence works | Samples passing initial tests |
|---|---:|---:|---:|---:|
| Original writer | 1.43 | 67% | 26% | 58% |
| Maintainability prompt | 1.43 | 70% | 25% | 60% |
| Ours (dpo3) | 1.45 | 71% | 25% | 64% |
| Static ranking (Radon) | 1.35 | 67% | 23% | 50% |
| Correctness-only | 1.47 | 72% | 25% | 66% |

Differences from the original writer (95% intervals):

| Method | Changes before first failure | First change works | Whole sequence works | Samples passing initial tests |
|---|---|---|---|---|
| Maintainability prompt | +0.00 (−0.10 to +0.10) | +3 pts (−1 to +8) | −1 pt (−5 to +4) | +2 pts (−3 to +8) |
| Ours (dpo3) | +0.02 (−0.11 to +0.19) | +4 pts (+0 to +9) | −1 pt (−6 to +5) | +6 pts (+2 to +12) |
| Static ranking | −0.08 (−0.23 to +0.08) | +0 pts (−6 to +8) | −3 pts (−8 to +1) | −8 pts (−18 to +1) |
| Correctness-only | +0.05 (−0.09 to +0.22) | +5 pts (+1 to +10) | −1 pt (−7 to +6) | +8 pts (+1 to +15) |

![Each method's difference from the original writer, with 95% intervals (trained writers: seed 42), and the estimates of training seeds 2 and 3 as open marks](../harness/results/figures/methods.png)

No method changes how far the editor gets. Our writer and the
correctness-only writer cannot be told apart on any measure (main measure
+0.03, −0.05 to +0.10, correctness-only minus ours), so the editing
outcomes in our pairs add nothing detectable to training on the same
programs. The one clear effect of training is on the first version: both
writers trained on the writer's own passing programs pass the initial
tests more often (+6 and +8 points); the Radon writer passes less often
(−8 points). Breaking earlier behaviour is rare for every writer (the
original writer's steps: 944 successes, 331 out of budget, 142 new-feature
failures, 12 earlier-behaviour failures, 5 both); most failures are the
editor running out of turns.

**Training seeds.** The proposal asks for three training seeds per
trained method. Our writer was trained twice more with the same pairs and
settings (seeds 2 and 3) and put through the same eval collection:

| Ours (dpo3), against the original writer | Changes before first failure | First change works | Whole sequence works | Samples passing initial tests |
|---|---|---|---|---|
| Seed 42 | +0.02 (−0.11 to +0.19) | +4 pts (+0 to +9) | −1 pt (−6 to +5) | +6 pts (+2 to +12) |
| Seed 2 | +0.06 (−0.03 to +0.14) | +6 pts (+2 to +11) | −0 pts (−4 to +3) | +4 pts (−0 to +10) |
| Seed 3 | +0.00 (−0.11 to +0.13) | +3 pts (−1 to +9) | −2 pts (−6 to +3) | +5 pts (−3 to +14) |
| Mean over the three seeds per task | +0.03 (−0.06 to +0.14) | | | |

No seed changes how far the editor gets. Every seed's first version
passes the initial tests a few points more often, and its first change
works a few points more often. race_telemetry, the task behind seed 42's
small gain, goes up with every seed (+1.03, +0.28 and +0.63); most other
tasks go both ways. The mean over seeds was computed after the results,
with the pooling used on the history suite (§7.5).

The correctness-only writer, trained the same way with seeds 2 and 3:

| Correctness-only, against the original writer | Changes before first failure | First change works | Whole sequence works | Samples passing initial tests |
|---|---|---|---|---|
| Seed 42 | +0.05 (−0.09 to +0.22) | +5 pts (+1 to +10) | −1 pt (−7 to +6) | +8 pts (+1 to +15) |
| Seed 2 | +0.10 (−0.04 to +0.24) | +4 pts (−1 to +8) | +4 pts (−2 to +10) | +7 pts (+0 to +14) |
| Seed 3 (15 tasks) | −0.01 (−0.11 to +0.12) | +2 pts (−2 to +6) | −2 pts (−8 to +4) | +5 pts (−2 to +13) |
| Mean over the three seeds per task | +0.04 (−0.07 to +0.18) | | | |

Seed 3 has no passing program on seat_reservation, so that task drops out
of its comparisons and of the mean over seeds. Over three seeds each,
correctness-only minus ours is +0.03 (−0.03 to +0.08) on the planned
measure and +0.01 (−0.07 to +0.12) per writer sample: the two still cannot
be told apart, and the editing outcomes add nothing to training on the
same programs.

The Radon writer, trained the same way with seeds 2 and 3:

| Static ranking (Radon), against the original writer | Changes before first failure | First change works | Whole sequence works | Samples passing initial tests |
|---|---|---|---|---|
| Seed 42 | −0.08 (−0.23 to +0.08) | +0 pts (−6 to +8) | −3 pts (−8 to +1) | −8 pts (−18 to +1) |
| Seed 2 (15 tasks) | +0.00 (−0.11 to +0.15) | +1 pt (−3 to +6) | −0 pts (−5 to +5) | −7 pts (−18 to +2) |
| Seed 3 (15 tasks) | −0.08 (−0.21 to +0.05) | −2 pts (−8 to +4) | −2 pts (−7 to +3) | −5 pts (−16 to +5) |
| Mean over the three seeds per task | −0.04 (−0.13 to +0.04) | | | |

Seeds 2 and 3 have no passing program on one task each (auction_house and
seat_reservation). Every Radon seed passes the initial tests less often
(128, 126 and 134 of 256 samples, against 148).

Over three training seeds per method, per task (computed after the
results; a task drops out of the first measure when any writer in the
comparison has no edited program there; per writer sample, a sample that
fails the initial tests counts as 0):

| Comparison | Changes before first failure | Per writer sample |
|---|---|---|
| Maintainability prompt − original writer | +0.00 (−0.10 to +0.10), 16 tasks | −0.02 (−0.11 to +0.06) |
| Ours − original writer | +0.03 (−0.06 to +0.14), 16 tasks | +0.06 (−0.04 to +0.17) |
| Correctness-only − original writer | +0.04 (−0.07 to +0.18), 15 tasks | +0.07 (−0.02 to +0.18) |
| Static ranking − original writer | −0.04 (−0.13 to +0.04), 14 tasks | −0.19 (−0.37 to −0.06) |
| Correctness-only − ours | +0.03 (−0.03 to +0.08), 15 tasks | +0.01 (−0.07 to +0.12) |
| Static ranking − ours | −0.06 (−0.23 to +0.07), 14 tasks | −0.25 (−0.48 to −0.07) |

With three seeds each, the result of the single-seed comparison holds:
no method changes how far the editor gets on the programs that pass, and
ours cannot be told apart from correctness-only. The one difference with
an interval clear of 0 is per writer sample, where the Radon writer does
worse than the original writer and than ours, because fewer of its
samples pass.

### 4.2 Comments

With every comment and docstring removed before the editor sees the code,
no writer's main measure moves by more than 0.02, and on the 52 programs
that had any, the editor does about as well without them (−0.04, −0.26 to
+0.19). Readability more broadly barely registers (§5.3): renaming
private names, data attributes and locals to meaningless ones and
removing comments and blank lines costs the editor 0.04 changes per
sequence (−0.17 to +0.07). No result depends on comments acting as hints.

## 5. Why nothing shows up on the original testbed

### 5.1 Diagnostics

| Check | Result | Reading |
|---|---|---|
| Held-out headroom: pick each task's best program by one sequence, score it on the other | train +0.03 (−0.04 to +0.10); eval +0.27 (+0.10 to +0.45) | a perfect selector of the writer's own programs gains almost nothing on train tasks |
| Do winners on sequence A win on sequence B? | 58% (47% to 68%) on train; two repetitions of the same sequence agree 60% | close to coin flips |
| Does dpo3's implicit reward rank held-out pairs? | 55% (47% to 63%) on dev and eval pairs; 97% on its training pairs | memorized, not learned |
| What separates winners from losers? | leave-one-task-out classifier 54% (43% to 64%); no feature replicates on eval; dpo3's code moved on no feature | nothing to learn |

Underneath all four: a two-way variance decomposition of one trial's
score within each task (programs and sequences random).

| Programs | Program | Program × sequence | Trial (editor randomness) |
|---|---:|---:|---:|
| Train | 4% (0% to 8%) | 2% | 95% |
| Dev | 4% (0% to 7%) | 0% | 96% |
| Eval | 11% (0% to 26%) | 0% | 89% |

![The variance of one trial's score within a task](../harness/results/figures/variance.png)

A program's mean over its 6 trials therefore measures its own lasting
part with a reliability of 0.18 on train tasks (0.42 on eval tasks). More
trials help slowly: 2 sequences × 10 repetitions give 0.40, 8 sequences ×
3 repetitions 0.47. The writer's passing programs are small (median 47
lines) and share one design in 30 of 36 train tasks, and the editor
rewrites whole files.

We set a gate for any further training: a program share of at least 25%
and held-out headroom above 0.3 on dev tasks.

### 5.2 Probes of the testbed

Each probe changes one part of the testbed and reruns the diagnostics on
the dev tasks (details and reproduce commands in
`harness/results/diagnostics.md`):

| Probe | Result | Program share |
|---|---|---:|
| Editor at temperature 0.2 instead of 0.7 | same results; headroom −0.00 | 1% (0% to 16%) |
| Editor sends SEARCH/REPLACE patches | whole sequence 25% against 53% | 1% (0% to 16%) |
| Tasks built so that design matters (pilot) | reusing and repeating designs fare alike | 0% |
| 7B editor | first change 40% against 72%, failures not tied to programs; headroom +0.03 | 7% (0% to 19%) |
| 3B editor | almost never finishes a change | – |
| Writer samples drawn with 8 design hints | no hint's programs beat their task's average | 2% (0% to 7%) |
| Editor sees an outline and opens code on demand | 0.94 changes per sequence against 1.23 | 0% (0% to 4%) |
| 3B writer | 8% of dev programs pass the initial tests | – |

Hand-written programs show what is missing (design probe): the editor
writes a change its own way whatever the program already offers. Asked to
build on the program's design, it does: a program that logs its
operations then passes undo in 4 of 6 trials, against 0 of 6 for the same
program keeping plain state. But the writer's own programs do not differ
in such ways, and design hints do not make them. Taken one change at a
time, 9 of the 72 first changes on the train tasks have a program share of
25% or more (stock_portfolio's undo: 4 programs always pass, 4 always
fail), but 43 have none, and a task's other change rarely favours the same
programs. A pair's label reflects how one change's edge case met one
program.

### 5.3 Readability

With every dev program obscured (no comments, docstrings or blank lines;
private names, data attributes and locals renamed), the 14B editor gets
1.21 changes per sequence instead of 1.25 (−0.04, −0.17 to +0.07), and its
first change works as often. The 7B editor does not notice either (+0.03,
−0.06 to +0.12). The writers' programs differ in readability far less than
that, so no change in names, comments or layout can show up in this
score.

## 6. Is it the noise, or the signal?

Section 5 shows the labels are noisy. It does not show whether noise
alone defeats the method: a learnable signal under the same noise might
still come through. We test this with a signal we know DPO can learn.

### 6.1 A learnable signal: Radon MI

The Radon writer learns its formula's preference and carries it over: on
114 Radon-ranked pairs of the base writer's eval-task programs, its
implicit reward (log-probability under the adapter minus under the base
model) prefers the higher-MI program 79% of the time (67% to 89%), and its
own eval-task programs score +0.43 base standard deviations higher on MI
(+0.04 to +0.88).

### 6.2 Degrading it

We retrain the Radon writer with dpo3's settings on degraded labels and
score the same held-out pairs:

- **Random swaps** of 15%, 30% and 50% of its 160 pairs. 30% makes two
  labels agree as often as the editing labels agree across sequences
  (0.7² + 0.3² = 0.58).
- **Per-program noise**, which is what the editing labels have: each
  program is ranked by its MI standardized within the task times √R plus
  Gaussian noise times √(1 − R), drawn once per program, so R is the
  reliability. R = 0.18 matches the editing scores. With 160 pairs matched
  per task to dpo3's (two seeds at 0.18), and with every unequal pair at
  0.18 (627 pairs).

![Held-out Radon pairs ranked like MI, by the noise in the training labels](../harness/results/figures/label_noise.png)

Random swaps behave as expected: 75% at 15%, 56% (39% to 73%) at 30%, 40%
at 50%; with 30% swapped the writer's programs no longer move up MI
(+0.06, −0.08 to +0.20). But random swaps contradict each other, so DPO
cannot fit them (final loss 0.67). Per-program noise never contradicts
itself, and that changes the picture. At R = 0.18, 160 pairs are a coin
toss (58% and 71% for two seeds); at 0.47, 74%; at 0.80, 81%. With every
pair at 0.18 the writer carries the preference over as well as with clean
labels, 81% (66% to 92%), although 31% of its pairs prefer the lower-MI
program. Spread over every pair of every program, what the noisy pairs
have in common is the signal. So our labels' noise explains why 160 pairs
could not be relied on; it does not by itself rule the method out.

### 6.3 The editing labels with every pair

We then train the matching writer on the editing labels: one mean
editing score per program and every pair whose scores differ (scorer
rule `aggregate`, no cap), 634 pairs from 36 train tasks, dpo3's settings
(dpo_all). It fits them tightly (final loss 0.33, against 0.59 for the
0.18 Radon writer). On the base writer's held-out editing pairs, paired
the same way:

| Ranker | Eval-task editing pairs (298, 16 tasks) | Dev-task editing pairs (98, 7 tasks) |
|---|---:|---:|
| Chosen program is shorter | 50% (39% to 60%) | 53% (39% to 67%) |
| Base model log-probability | 56% (48% to 64%) | 57% (46% to 68%) |
| dpo3 (160 pairs) | 52% (48% to 57%) | 37% (28% to 47%) |
| **dpo_all (634 pairs)** | **54% (49% to 61%)** | **47% (29% to 66%)** |

Held-out editing labels are noisy too, so even a writer that had learned
their signal could not rank them all correctly. How far it could get
follows from the control: over every pair of the Radon eval programs, the
0.18 Radon writer ranks 71% like MI, and against MI degraded to the eval
editing scores' reliability (0.42) it ranks 65% (58% to 71% over 400
draws of the noise). dpo_all ranks 54%, no better than the base model's
own log-probability.

![Held-out Radon pairs and held-out editing pairs ranked by the Radon and editing writers](../harness/results/figures/heldout.png)

With matched noise and pair count, DPO learns MI's preference and not the
editing labels'. What the editing scores share within a task does not
point the same way across tasks.

The main measure agrees. In the full eval collection with the editor,
dpo_all completes −0.00 changes before the first failure against the
original writer (−0.11 to +0.12) and −0.03 against dpo3 (−0.19 to +0.09).
That is over 14 tasks: on rover_fleet and task_board none of its samples
pass the initial tests. Fewer of its samples pass than the original
writer's (−13 points, −26 to +0) or dpo3's (−20, −32 to −8). Four times
the pairs train the writer harder on these labels and cost correctness,
but leave the editor's results unchanged.

The 627-pair Radon writer's own eval-task code moves up MI like the clean
writer's: +0.58 of the original writer's standard deviations (+0.16 to
+1.11), against +0.43 (+0.04 to +0.88). Its correctness collapses, though:
on 7 of the 16 eval tasks none of its samples pass the initial tests. By
contrast, dpo_all's code mainly gains docstrings (+3.65 standard
deviations), which have nothing to do with editing scores (within-task
correlation −0.16).

## 7. A testbed where the program decides

Sections 5 and 6 put the problem in the testbed, not in the training
method. So we built a second testbed around the one setting where design
decided the outcome (the design probe of §5.2). We ran the method on it
with the same writer and editor.

### 7.1 The history suite

There are 30 new task families: 16 train, 4 dev and 10 eval
(`harness/tasks/HISTORY_SUITE.md`). Each specification has composite
operations (move everything from one place to another, close one place
into another, merge) and getters that return things in the order they were
added. It never says how to store the state. Every sequence contains an
undo change: undo reverses the most recent successful call that changes
the state, a composite call as a whole, and restores order and removed
things exactly. Sequence s1 starts with undo. Sequence s2 starts with
another change and has undo second. Eval sequences have 3 changes,
including one of the eval-only kinds. The editor uses the prompt that asks
it to build on the program's design, with 5 turns per change (only 2.3% of
the successful steps in our store had needed more) and one trial per
sequence. These settings were fixed before any eval trial.

Two obstacles came up on the first three train tasks:

- **Undo failed for every program alike:** 1 of 92 trials succeeded, and
  the program's share of the score was 0%, with no held-out headroom, so
  that first collection failed the gate of §5.1. The editor writes undo as
  inverse calls to the program's own methods, which record themselves
  again, and once stuck it resends its file until its turns run out. A
  hand-written probe on one task separated the designs. Undo as the first
  change worked in 2 of 3 trials for a program that makes each change on a
  deep copy of its state and keeps the copy only if the call succeeds, and
  in 0 of 3 for the same program changing its state in place.
- **The writer never wrote that design.** It ignored it when described in
  prose (2 of 35 passing programs) and when given as a code fragment (1 of
  24). A complete small example class for an unrelated specification, which
  names no task, change or undo, was followed by every sample shown it.

The train collection shows that example to three quarters of the 16
samples per task. The pairs keep the plain prompt, so the trained writer
has to adopt the design without seeing the example. On the 16 train
tasks, the programs with the copy design score 0.76 changes per sequence
and the others 0.40. Measured against their task's mean, that is +0.16
(95% interval +0.08 to +0.26) against −0.13 (−0.22 to −0.05). On the
original testbed no hint did this (§5.2). We did not recompute the gate's
two numbers for this collection; this difference between designs took
their place. Scoring every unequal pair of
mean scores gives 83 pairs, and 74 of them prefer a copy-design program.

### 7.2 Training

Plain DPO with dpo3's settings didn't change the writer: 0 of its 21
passing dev programs used the copy design, as for the original writer (0
of 30). A copy-design program is very unlikely under the plain prompt, and
DPO can widen its margin by making both programs less likely. So we add
the chosen program's per-token negative log-likelihood to the loss, with
weight 1. This is DPO+NLL, as in RPO (Pang et al., 2024), and the same
loss as our correctness-only control. The learning rate and epochs were
chosen on the dev tasks only (writer samples, no editing), by rules
written down before each round of training:

| Setting | lr, epochs | Passing dev programs | Copy design among them |
|---|---|---:|---:|
| Original writer | – | 30 | 0 |
| Plain DPO | 2e-5, 2 | 21 | 0 |
| A | 2e-5, 2 | 27 | 0 |
| **D (ours)** | **3e-5, 3** | **20** | **10** |
| C | 5e-5, 2 | 18 | 11 |
| B | 5e-5, 3 | 7 | 4 |

B learned the design but overfit and lost correctness. The eval only
scores tasks where both writers have a passing program, so B would have
dropped tasks. Its eval was stopped during writer sampling, before any
editing. C and D were then added under a revised rule: a setting needs at
least two thirds of the original writer's passing programs, and then the
most passing copy-design programs wins. That rule picked D.

The control is SFT on the same train collection's passing programs: 83
programs, both designs, plain prompt, with D's lr and epochs and no
editing outcomes. It has the same programs and the same amount of
training, and lacks only the editor's preferences. On the dev tasks, 1 of
its 29 passing programs used the copy design.

### 7.3 Results

Our writer was trained three times with setting D, with seeds 42, 43 and
44 (same pairs, settings and code; the seed changes the LoRA
initialisation and the order of the pairs). The tables use 9 eval tasks:
recipe_binder has no edited program for seed 42 or the control. Seed 44 also has no passing sample on spare_parts, so its
comparisons use 8 tasks. Seed 44's comparisons were fixed before it was
trained. Intervals come from the paired task bootstrap as before
(`harness/results/hist2_eval.md`).

| Writer | Changes before first failure (of 3) | First change works | Whole sequence works | Samples passing initial tests |
|---|---:|---:|---:|---:|
| Original writer | 0.31 | 31% | 0% | 64% |
| Correctness-only (SFT) | 0.33 | 30% | 0% | 53% |
| **Ours (DPO+NLL, D), seed 42** | **0.55** | **41%** | **6%** | **42%** |
| **Ours, seed 43** | **0.73** | **46%** | **11%** | **53%** |
| **Ours, seed 44** (8 tasks) | **0.73** | **46%** | **10%** | **52%** |

| Difference (95% interval) | Changes before first failure | First change works | Whole sequence works | Samples passing initial tests |
|---|---|---|---|---|
| Correctness-only − original | +0.02 (−0.03 to +0.06) | −1 pt (−6 to +4) | +0 pts | −11 pts (−21 to −1) |
| Ours (seed 42) − original | +0.24 (+0.10 to +0.39) | +10 pts (+5 to +15) | +6 pts (+0 to +11) | −22 pts (−38 to −5) |
| Ours (seed 43) − original | +0.43 (+0.20 to +0.66) | +15 pts (+7 to +24) | +11 pts (+3 to +20) | −11 pts (−28 to +7) |
| Ours (seed 44) − original | +0.45 (+0.23 to +0.69) | +17 pts (+11 to +24) | +10 pts (+2 to +20) | −9 pts (−22 to +5) |
| Ours (seed 42) − correctness-only | +0.22 (+0.07 to +0.40) | +10 pts (+2 to +19) | +6 pts (+0 to +11) | −11 pts (−24 to +1) |
| Ours (seed 43) − correctness-only | +0.41 (+0.18 to +0.66) | +16 pts (+7 to +26) | +11 pts (+3 to +20) | +0 pts (−13 to +12) |
| Ours (seed 44) − correctness-only | +0.41 (+0.19 to +0.66) | +16 pts (+10 to +21) | +10 pts (+2 to +20) | +2 pts (−5 to +9) |

Seed 44's row and pass-rate differences are on its 8 tasks (52% of its
samples pass there, against the original writer's 61%); on the 9, 46%
against 64%. Seed 43 and the original
writer both have an edited program on recipe_binder too. With it, their
planned 10-task comparison gives +0.53 (+0.26 to +0.83), but that task
rests on one passing sample per writer.

The editor completes more changes on our writer's programs than on the
original writer's, with all three training seeds. Training on the same
programs without the editing outcomes gains nothing, so the gain comes
from the editing outcomes. Its size depends on the training seed. Seed 43
gains nearly twice as much as seed 42 on the same tasks (difference +0.18,
+0.04 to +0.32), and seed 44 about as much as seed 43 (+0.07, −0.10 to
+0.26). The task bootstrap does not include training-seed variation, and
three seeds measure it only roughly.

The gain has a cost in correctness:

- **Seed 42:** 22 points fewer of its samples pass the initial tests, half
  of that shared with the control.
- **Seed 43:** 11 points fewer, the same as the control.
- **Seed 44:** 18 points fewer on the 9 tasks. It has no passing sample on
  spare_parts, where the original writer passes 14 of 16; on its 8 tasks it
  passes as often as the control.

If a sample that fails the initial tests counts as 0 changes (a measure
computed after the results for seeds 42 and 43, all 10 tasks), the
original writer scores 0.17 changes per sample, the control 0.16, seed 42
0.23, seed 43 0.37 and seed 44 0.31. Against the original writer that is
+0.05 for seed 42 (−0.04 to +0.15), +0.19 for seed 43 (+0.05 to +0.36) and
+0.14 for seed 44 (−0.05 to +0.34). So the gain is clear for programs that
pass their tests, which are the ones an editor would be given. Per sample,
it is positive with every seed but clear with one.

The editor gets unstuck more often:

- **Run out of turns:** 47% of steps on the original writer's programs; on
  ours, 28% with seed 42 and 27% with seed 43.
- **Succeed:** 23% on the original writer's programs; on ours, 38% and 46%.
- **Undo first:** no original-writer program gets its first change done (0
  of 69). On ours, 7 of 51 do with seed 42 and 14 of 64 with seed 43.

The gain is not the copy design we trained toward, as far as our
classifier can tell:

- On eval, our writer's programs classified as copy designs score lower
  than its other programs: 0.38 against 0.79 with seed 42, 0.52 against
  0.97 with seed 43 and 0.69 against 0.81 with seed 44.
- The undo-first successes are mostly in-place programs: all 7 with seed
  42, and 11 of 14 with seed 43.

The classifier counts any deep copy in a mutating method, so it is crude.
The property that makes our writer's programs easier to edit is not
captured by it, nor by length, number of methods or number of classes.
§7.8 finds and tests it. Undo fails when a composite method works by
calling the class's other state-changing methods. Most of our writer's
copy-labelled programs are built that way, and most of its in-place
programs are not.

**Against the prompt it was trained from.** Our writer's training samples
were drawn with the worked example in the prompt. So the original writer,
given the same example on every eval sample, is a control that needs no
training: if it does as well, training adds nothing beyond the prompt.
Four eval tasks changed after the runs above (a later commit added Usage
sections to files the models never see, but which the task hash covers),
so the prompted writer was run on those 4 with their earlier files, like
the other writers. The comparison uses all 10 tasks (9 for seed 42 and the
correctness-only control, which have no edited program on one; 8 for seed
44). The prompted control was run after seeds 42 and 43 and before seed
44, so seed 44's comparisons with it were fixed before seed 44 was
trained, including the two that were computed after the results for the
other seeds.

| Difference (95% interval) | Changes before first failure | First change works | Samples passing initial tests |
|---|---|---|---|
| Prompted − original | +0.56 (+0.37 to +0.75) | +28 pts (+15 to +38) | −39 pts (−54 to −23) |
| Ours (seed 42) − prompted | −0.33 (−0.62 to −0.00) | −15 pts (−28 to −1) | +21 pts (−1 to +40) |
| Ours (seed 43) − prompted | −0.03 (−0.38 to +0.35) | −4 pts (−21 to +15) | +29 pts (+9 to +44) |
| Ours (seed 44) − prompted | −0.19 (−0.41 to −0.01) | −12 pts (−23 to +1) | +37 pts (+23 to +51) |
| Correctness-only − prompted | −0.55 (−0.76 to −0.36) | −26 pts (−35 to −16) | +32 pts (+19 to +45) |

- **On programs that pass, the prompt does at least as well as training.**
  Seed 43 matches the prompted writer; seeds 42 and 44 fall below it.
- **The prompt gets there only through the copy design.** All 31 passing
  programs of the prompted writer are copy designs, against about half of
  ours. 81% of its samples fail the initial tests (42% for the original
  writer).
- **A generic prompt does not.** The original writer told only to write
  maintainable, easy-to-change code completes 0.31 changes on the same 9
  tasks, the original writer's level. That run was on a different machine
  (a cluster GPU with an Apptainer sandbox), so it is not matched and has
  no interval (`harness/results/hist2_maintain_nexus.md`).
- **Per sample, the prompt gains nothing, and our writer's gain over it is
  not established.** Counting failing samples as 0, the original writer
  scores 0.17 changes per sample, the prompted writer 0.14, and ours 0.23,
  0.37 and 0.31. Against the prompted writer that is +0.09 (−0.02 to
  +0.22), +0.23 (+0.05 to +0.43) and +0.17 (−0.02 to +0.40). The test
  fixed for seed 44 does not exclude 0. Averaged over the three seeds per
  task (computed after the results), it is +0.16 (+0.01 to +0.34); on
  programs that pass, the same average is −0.30 (−0.52 to −0.09, 8 tasks).
  Against the prompted control with twice the samples (§7.5) these are
  +0.15 (−0.02 to +0.35) and −0.27 (−0.57 to +0.04), so the per-sample
  average is borderline.
- **Our writer's gain comes from a different kind of program.** Within
  tasks, our writer's in-place programs score above the original writer's
  in-place programs: +0.47 (+0.24 to +0.70, 6 tasks), +0.60 (+0.22 to
  +0.99, 9 tasks) and, as the test fixed for seed 44, +0.55 (+0.18 to
  +0.96, 7 tasks). The correctness-only control's do not (−0.01). Our
  writer's in-place programs score about as well as the prompted writer's
  copy programs (+0.04, +0.09 and −0.12); its copy programs score lower
  (−0.49, −0.15 and −0.26).

So on this testbed, training on the editing outcomes does not beat the
prompt the training samples were drawn with, on the measure we planned:
one seed matches it and two fall short. Training gets there without the
prompt at test time, with fewer failing samples, and through in-place
programs that the prompt does not produce and that the editor extends as
far as the prompted copy programs. Per writer sample, it does better than
the prompt with every seed, but clearly with only one, or averaged over
the three. Whether training can go beyond what a prompt gives is the
question of §7.4 and §7.5.

**Imitating the editor's choices** (run last, seed 42 only, its tests
fixed beforehand). D's NLL term is fine-tuning on its chosen programs, so
a writer fine-tuned only on those, with the control's recipe and number of
rows, is D without the preference term. The editor's choice shifts the
programs: 74 of D's 83 chosen programs are copy designs, against 37 of the
control's 83. On the 8 eval tasks where every writer has an edited
program, this writer completes 0.63 changes before the first failure,
against 0.33 for the original writer, 0.35 for the control and 0.59 for D
at seed 42:

| Difference (95% interval) | Changes before first failure | Per writer sample |
|---|---|---|
| Chosen programs − correctness-only (primary) | **+0.28 (+0.08 to +0.54)** | +0.08 (+0.01 to +0.16) |
| Ours (seed 42) − chosen programs | −0.04 (−0.21 to +0.09) | −0.01 (−0.11 to +0.07) |
| Chosen programs − original | +0.30 (+0.10 to +0.53) | +0.07 (+0.01 to +0.12) |

It passes the initial tests more often than D (52% against 42%; the
original writer 63%). Its programs are the least nested and most private
of any writer so far (44% of trials, §7.8), and the line of §7.8 predicts
its score from that share (0.62 against 0.63). So the editing outcomes
work through which programs the writer imitates: fine-tuning on the
program the editor got furthest on gives D's gain at this seed, and the
rejected programs add nothing we can measure.

### 7.4 Foresight instead of a hint

The worked example names the design that wins, and we wrote it. A writer
trained on samples drawn with it can at best learn what we already knew.
Foresight replaces the example with the task's own later change requests,
shown while the training samples are drawn: "these changes will be
requested later; don't implement them now, but make them easy to add". The
writer is then trained on the plain prompt, so it has to write that way
without seeing the future. This is context distillation (Askell et al.,
2021; Snell et al., 2022) of knowledge of the future. The writer, not we,
decides how to prepare, and the editor judges whether it worked. To our
knowledge, no earlier work distills future change requests into a code
writer: the closest prompt for maintainability (MaintainCoder) or train on
static quality scores (ReaL).

A program that implements a later change early would make the next change
trivial for the wrong reason. We flag one when it defines a public name or
keyword parameter that only a later request asks for (0 of 500 plain
programs are flagged) and leave such programs out of every comparison and
all training data.

Before any training collection, a gate on each testbed's dev tasks, with
rules fixed in the configs beforehand, asks whether foresight programs that
don't implement a change early score at least +0.1 changes per sequence
above plain ones, with at least half the plain pass rate. On the original
testbed, a program share of the variance of at least 10% and above the
plain programs' (19% with 2 repetitions on these dev tasks) also passes. If a gate passes, two writers are trained on
the same foresight samples, foresight-SFT (no editor) and foresight
DPO+NLL (pairs ranked by the editor), and evaluated with the plain prompt
against the original writer, the correctness-only control and D.

**The writer cannot hold back.** On the history suite's 4 dev tasks, 13 of
the 14 passing foresight programs implement at least one later change
(undo in most), and 14 of 64 foresight samples pass the initial checks
against 30 of 64 plain ones. Only one program is left once the early
implementers are out, and it was not edited, so the gate fails on both
counts. The fear was that the writer would ignore foresight, as it ignored
prose design hints; instead it follows the change requests and not the
instruction to wait. We stopped the original testbed's gate, which used the
same instruction.

**Fallback: write the final version, then pare it down.** Each foresight
sample now asks for the final version, with the specification and every
later change implemented, and what only the changes need is then deleted.
The pared-down program is the candidate; programs where a later change's
name survives are still left out. We delete in two ways, each gated on the
same dev tasks with the same rule fixed beforehand:

- **By the writer.** The program goes back to the writer, which is asked to
  delete what only the changes need and keep the rest, including the
  records the program keeps. In the first programs we looked at, it deleted
  the history along with undo, which leaves a plain program.
- **By code.** Every function, method and class whose name only a later
  change asks for is cut out, with every one-line guard that raises one of
  those classes; the rest stays as the writer wrote it. The history
  survives (in all 16 seed_vault samples).

| Dev gate (4 tasks) | Samples passing initial tests | Implement a change early | Changes before first failure vs plain (2 tasks) |
|---|---|---|---|
| Plain prompt | 30 of 64 | – | – |
| Foresight, "don't implement them yet" | 14 of 64 | 13 of 14 | no program left to compare |
| Final version, pared down by the writer | 15 of 64 | 0 of 15 | −0.06 (−0.12 to +0.00) |
| Final version, pared down by code | 17 of 64 | 0 of 17 | −0.06 (−0.12 to +0.00) |

All three fail the rule, so no foresight writer was trained. The
writer-pared programs are plain again (14 of 15): the writer deleted the
history along with undo. The code-pared programs all keep their undo log,
yet the editor gets no further with them than with plain programs. Even
the first gate's programs that already contained an undo (and more) score
only a little above plain ones on seed_vault, the one task where both were
edited (0.44 against 0.38). On these 4 dev tasks, with one trial per
sequence, knowing the future does not give this writer programs that this
editor finds easier to change. Our reading is that the editor needs a
particular design (a copy of the state, or private state changed in few
places), not just a record of the operations, and knowing the changes
does not lead the writer to it; the worked example names it. We did not
run the pare-down fallback on the original testbed, which has less design
room.

### 7.5 A second round on the writer's own samples

Our writer's training pairs came from samples drawn with the worked
example. Its own samples, drawn with the plain prompt, already differ in
design: about half of its passing eval programs are copy designs and half
are in-place. A second round trains on those alone:

- **Samples:** seed 42 of our writer wrote 16 samples per train task with
  the plain prompt and the first round's settings. 117 of 256 passed the
  initial tests and 97 were edited.
- **Pairs:** every unequal pair of mean editing scores, 171 pairs.
- **Training:** DPO+NLL continued from our writer merged into the base
  weights, so the reference model is our writer.

The plan and its four comparisons were fixed before the run.

At the first round's setting (lr 3e-5, 3 epochs), correctness collapses:
2 of 64 dev samples pass, and the dev rule asks for 20. The milder setting
(lr 2e-5, 2 epochs) passes 10. Neither meets the rule, so, as fixed
beforehand, the one with more passing programs went to the eval. That one
seed's gain over its starting point (+0.36) was about the size of the
spread between the first round's seeds. So it was trained twice more, with
seeds 43 and 44, with the comparisons fixed before those runs. Their dev
checks pass 9 and 12 programs.

| Second round, per seed | Seed 42 (8 tasks) | Seed 43 (9 tasks) | Seed 44 (9 tasks) |
|---|---|---|---|
| Changes before first failure | 0.85 | 0.88 | 0.95 |
| − original writer | +0.56 (+0.34 to +0.77) | +0.57 (+0.25 to +0.93) | +0.64 (+0.34 to +0.99) |
| − correctness-only | +0.52 (+0.32 to +0.71) | +0.55 (+0.21 to +0.94) | +0.62 (+0.30 to +0.99) |
| − prompted | −0.08 (−0.37 to +0.17) | −0.00 (−0.42 to +0.47) | +0.07 (−0.24 to +0.40) |
| − ours seed 42 (its start) | +0.36 (+0.18 to +0.58) | +0.32 (+0.04 to +0.66) | +0.40 (+0.11 to +0.78) |
| − prompted, per sample (10 tasks) | +0.17 (−0.02 to +0.36) | +0.16 (+0.01 to +0.30) | +0.21 (+0.04 to +0.43) |
| Samples passing initial tests (10 tasks) | 35% | 40% | 38% |

Averaged over each writer's three seeds per task:

| Over three seeds (95% interval) | Programs that pass (8 tasks) | Per writer sample (10 tasks) |
|---|---|---|
| Second round − first round | +0.20 (+0.01 to +0.43) | +0.02 (−0.07 to +0.11) |
| Second round − prompted | −0.11 (−0.35 to +0.09) | +0.18 (+0.02 to +0.35) |
| First round − prompted (computed after the results) | −0.30 (−0.52 to −0.09) | +0.16 (+0.01 to +0.34) |

- **A second round adds to the first on programs that pass:** +0.20 over
  three seeds each, with an interval just clear of 0. Per sample it adds
  nothing: its programs score higher, but slightly fewer of its samples
  pass (38% against 42% on average).
- **On programs that pass, it reaches the prompt.** All three seeds are
  level with the prompted writer (−0.08, −0.00, +0.07), where the first
  round had one level and two below.
- **Per writer sample, it is ahead of the prompt.** Over seeds +0.18
  (+0.02 to +0.35), and seeds 43 and 44 each with intervals that exclude 0
  (16-sample control). It is ahead because about twice as many of its
  samples pass the initial tests (38% against 19%), at about the same
  score per passing program.
- **Against the original writer, it gains +0.56 to +0.64.** Only 35% to
  40% of its samples pass the initial tests (original writer 58%).
- **About half of its passing programs are in-place designs.** On seed
  42, two thirds were, but seeds 43 and 44 did not repeat that. Within
  tasks, its in-place programs score well above the original writer's
  (+0.54 to +0.71) and as well as the prompted writer's copy programs.
  The pairs did not favor either design as a class: in the round's train
  collection, both scored about their task's mean (copy +0.06, in-place
  −0.04).

These comparisons use the prompted control's 16 samples per task, which
gave it only 1 to 3 passing programs on most tasks. So the control was
rerun with 32 samples per task, its first 16 the same, with the
comparisons fixed beforehand. The new samples pass about as often (21%),
and every estimate moves by 0.03 or less. Over seeds, the second round
against the 32-sample control is −0.08 (−0.39 to +0.22) on programs that
pass and +0.17 (+0.00 to +0.34) per sample; seed 44 alone is +0.20 (+0.02
to +0.43) per sample. The first round over seeds is −0.27 (−0.57 to
+0.04) and +0.15 (−0.02 to +0.35) against it (computed after the
results).

So a second round on the writer's own samples, with no worked example in
its new pairs, brings the programs that pass up to the prompt's level. Per
writer sample, it is ahead of the prompt by about 0.17 changes with both
controls. That beat the planned test against the 16-sample control, but
against the 32-sample one the interval starts at 0, so the lead is
borderline. It does not go beyond the prompt on programs that pass.

### 7.6 A second editor

Every result so far uses an editor from the writer's own model family. If
the trained writers' programs were easier to change only for that editor,
the result would be about suiting one model, not about code that is
easier to change. So the history-suite eval was repeated with an editor
from another family. The plan, a usability rule and three comparisons
were fixed before each run.

- **Choosing the editor.** The editor had to come from outside the Qwen
  family and fit the GPU with an 8k context.
  - It also had to pass a usability rule on the dev tasks: on the original
    writer's dev programs, the first change must work in at least 23% of
    the 48 trials, half the 14B editor's 46%.
  - DeepSeek-Coder-V2-Lite (16B mixture of experts) got 12% and was
    dropped.
  - Phi-4 (14.7B, Microsoft, 4-bit) got 33%.
  - Gemma 3 12B was next in line and was not needed.
- **Reading its replies.** Phi-4 writes code blocks without the file label
  and never sends RUN_CHECKS or DONE. Three settings, the same for every
  writer, read such replies:
  - leading whitespace is removed;
  - a single unlabelled block counts as the one file the editor may
    change;
  - code sent without a command is checked.

  They change how a reply is read, not what the editor sees or how a step
  is scored.
- **Everything else is as in §7.3 and §7.5:**
  - the stored samples of the original writer, the prompted writer and
    both trained writers' three seeds;
  - the 10 eval tasks, with one trial per sequence.

  On the original writer's eval programs, Phi-4 does about as well as the
  14B editor (0.33 changes before the first failure against 0.28).

| Over three seeds, fixed beforehand (95% interval) | Phi-4 | 14B editor, same programs |
|---|---|---|
| Second round − original writer | +0.68 (+0.40 to +1.06) | +0.54 (+0.32 to +0.77) |
| First round − original writer | +0.28 (+0.20 to +0.37) | +0.34 (+0.17 to +0.53) |
| Second round − prompted | +0.01 (−0.42 to +0.42) | −0.11 (−0.35 to +0.09) |
| Second round − prompted, per writer sample | +0.14 (−0.07 to +0.32) | +0.18 (+0.02 to +0.35) |

- **The gain carries over.** With Phi-4, every one of the six trained
  writers' intervals against the original writer excludes 0:
  - first round: +0.19, +0.41 and +0.39;
  - second round: +0.45, +0.89 and +0.79.

  Over seeds, the gains are about the same as with the 14B editor.
- **The in-place programs carry it again** (computed after the results).
  - With Phi-4, the trained writers' in-place programs score above the
    original writer's (+0.39 to +1.03).
  - Over the 418 programs both editors edited, a program's score under one
    editor correlates with its score under the other at 0.45 within tasks
    (0.30 to 0.58), and about as much within each design class.
  - So the two editors largely agree on which programs are easy to change,
    although each program has only two trials per editor.
- **The comparison with the prompt does not change.** On programs that
  pass, the second round is level with the prompt. Per writer sample it is
  ahead by about as much as with the 14B editor, but the interval includes
  0, so that lead is not confirmed. Phi-4 does better than the 14B editor
  on copy programs (0.78 against 0.60 per task), which helps the prompted
  writer, all of whose passing programs are copies.

### 7.7 Other train collections

The first round's three seeds were all trained on the 83 pairs of one
train collection. Only the training seed changed, never the programs or
their editing trials. A teammate's run on a GPU cluster trained the same
recipe on a fresh collection of the same config (89 pairs) and gained only
+0.05 (−0.06 to +0.18) over the original writer. That run used other
hardware and another sandbox, so it is not matched to ours. So we repeated
the test on our own machine, with the plan and comparisons fixed
beforehand:

- **Collections.** Two new draws of the first round's train collection:
  samples 16 to 31 and 32 to 47 of the same writer, prompt and worked
  example, with new editing trials. None of their programs is in the
  original draw.
  - They have 73 and 85 passing programs (the original 84) and give 109
    and 127 pairs (83).
  - In all three, copy programs score above their task's mean.
- **Training and eval.** Training is the first round's recipe, with nothing
  chosen again (seed 42). The eval is as in §7.3.

| Fixed beforehand (95% interval) | Changes before first failure |
|---|---|
| Draw 1 − original writer (10 tasks) | +0.12 (+0.04 to +0.22) |
| Draw 2 − original writer (9 tasks) | +0.16 (+0.06 to +0.28) |
| Draw 1 − first round seed 42 (9 tasks) | −0.13 (−0.26 to −0.02) |
| Draw 2 − first round seed 42 (8 tasks) | −0.15 (−0.27 to −0.04) |
| Both draws − original writer (9 tasks) | +0.15 (+0.06 to +0.25) |
| Both draws − first round, 3 seeds (7 tasks) | −0.25 (−0.40 to −0.12) |

- **The gain replicates.** Both new collections give a writer whose passing
  programs the editor changes further than the original writer's.
- **It is about half as large.** Both fall below the first round's seed 42,
  and over seeds and draws they trail the first round by 0.25 changes.
- **Per writer sample, they gain nothing.** The gain is +0.02 (−0.07 to
  +0.13), because only 42% and 39% of their samples pass the initial tests
  (original 58%, first round 38% to 48%).
- **The difference is in the in-place programs** (computed after the
  results).
  - The first round's in-place programs score +0.47 to +0.60 above the
    original writer's.
  - The new writers' score +0.10 and +0.19.
  - Their copy programs are as far below the prompted writer's as the
    first round's seed 42 (about −0.56).
  - They also write fewer copy programs (24% and 33% against 48%), although
    their pairs favoured that design at least as strongly.

So the history-suite gain is not one collection's luck. But how much of it
a writer gets depends on which programs and trials its pairs come from. The
first round's recipe was chosen on the dev tasks with its own collection,
so the new draws, with nothing chosen on them, are the cleaner estimate of
what the recipe gives: about +0.15 on programs that pass, and nothing per
writer sample. The cluster run's +0.05 lies below both draws, in the same
direction.

**All three collections together.** We then trained the same recipe, again
with nothing chosen, on the pairs of all three collections at once (319
pairs, almost four times the first round's), with three seeds. The plan
and comparisons were again fixed beforehand.

| Fixed beforehand (95% interval) | Changes before first failure |
|---|---|
| All three, 3 seeds − original writer (8 tasks) | +0.17 (+0.12 to +0.22) |
| All three − first round, 3 seeds each (7 tasks) | −0.19 (−0.39 to −0.01) |
| All three − the two new draws (7 tasks) | +0.03 (−0.03 to +0.12) |
| All three − prompted writer (8 tasks) | −0.35 (−0.58 to −0.12) |

- **The gain is steady across seeds:** +0.17, +0.19 and +0.18 over the
  original writer, each interval above 0. The first round's seeds ranged
  from +0.24 to +0.45.
- **It is no larger than with one new collection,** and still below the
  first round.
- **Per writer sample, still nothing:** +0.02 (−0.09 to +0.13). Only 32% to
  42% of the samples pass the initial tests (original 58%).
- **The writers copy less than the first round** (21% to 27% of passing
  programs, against 48%). Their gain comes from in-place programs the
  editor changes more easily than the original writer's (+0.13 to +0.27,
  computed after the results).

So more pairs make the gain steadier but not larger. The recipe gives
about +0.15 to +0.17 changes on programs that pass, whichever new
collection its pairs come from. The first round's larger gain belongs to its own
collection.

**Correctness pairs added.** Every writer trained on editing pairs loses
initial correctness, and that loss cancels its gain per writer sample. So
we added 120 correctness pairs to the 319: for each task, the first 4
samples that fail their initial tests, each paired with a passing program
of the same task. We trained three seeds with nothing chosen again, and
fixed the plan and the comparisons beforehand.

| Fixed beforehand (95% interval) | Per writer sample | Programs that pass |
|---|---|---|
| With correctness pairs, 3 seeds − original writer | +0.00 (−0.08 to +0.08) | +0.06 (+0.01 to +0.11) |
| With − without them (all three collections) | −0.01 (−0.12 to +0.07) | −0.10 (−0.19 to +0.00) |
| With them − first round, 3 seeds each | −0.12 (−0.23 to −0.03) | −0.31 (−0.52 to −0.13) |
| With them − prompted writer | +0.04 (−0.04 to +0.13) | −0.57 (−0.77 to −0.37) |

The per-sample comparison with the original writer was the primary one.
Comparisons on programs that pass use the 6 tasks where every writer has
one; per sample uses all 10.

- **Correctness comes back.** Two seeds pass the initial tests about as
  often as the original writer (56% and 54%, against 58%), the third 41%.
- **The gain goes with it:** +0.06 on programs that pass, against +0.17
  without the correctness pairs, and nothing per sample.
- **No copy designs are left:** none of the 241 passing programs. The
  correctness pairs mostly reject failing copy programs (98 of 120), and
  the writers dropped the design as a whole.

So correctness pairs move the writer along the trade-off between passing
its tests and being easy to change; they do not escape it.

![History-suite gains over the original writer on programs that pass](../harness/results/figures/history_editability.png)

*Gains over the original writer on programs that pass their initial
tests, with paired-task 95% intervals. Rows with three seeds show the
pooled estimate over seeds; the fresh-collection row pools two draws.*

### 7.8 What makes a program easy to add undo to

§7.3 left a puzzle: our writer's programs that the classifier calls copy
designs edit worse than its in-place programs. Undo is the first change
of one of the two eval sequences on every task, and the change that
decides most scores, so we looked at which programs take it. We found
candidate causes after the results. We then tested each by editing
programs in one respect only, with the comparison fixed before the run
(`harness/results/undo_mechanism.md`).

**What the programs show.** Call a program *nested* if a composite method
(consolidate, close_vault, merge_locks) calls another public
state-changing method of the class (withdraw, deposit):

- **Undo almost never works on nested programs.** Over all 17
  history-suite eval writers, it works in 2 of 631 trials that reach it,
  against 213 of 920 (23%) on the others. Within writer and task, nesting
  costs the trained writers 0.71 changes (0.53 to 0.89).
- **Nesting is the copy-label gap.** 74% of our writer's copy-labelled
  trials are nested, against 32% of its in-place ones. Holding nesting
  fixed, the label makes no difference (−0.07, −0.33 to +0.20).
- **Where the state lives also goes with success.** Among not-nested
  programs, those whose state attributes are all private (`self._vaults`)
  get undo in 40% of the trained writers' trials, those with a public one
  in 5%.
- **The two properties track the writers.** A writer's share of trials on
  programs that are both not nested and private goes with its mean score
  (correlation 0.86 over the 17 writers). It is 0% for the original
  writer, 31% to 54% for the first round and 53% to 64% for the second.

**What the editor writes.** We labelled the program after the undo step in
every stored trial. Undo works almost only when the editor saves a copy of
the whole state and assigns it back: 48% of such trials on not-nested
private programs. With any other design (calling the opposite operation,
or patching single entries) it works in 1 of 496. On nested programs even
the state save fails (2 of 421).

**Three controlled edits.** Each probe makes two variants of every
program. The eval editor does the undo change once on each, with the same
seed for both, and we compare the share of programs whose undo works.

| Probe | Edit | Undo works | Difference (95% over tasks) | Sign test |
|---|---|---|---|---|
| 30 of our writer's nested programs | composites call a private copy of each method instead of the public one | 0 → 0 of 30 | +0.00 | p = 1 |
| 28 not-nested programs with public state | an underscore added to every state attribute | 1 → 3 of 28 | +0.07 (+0.00 to +0.17) | p = 0.63 |
| 26 of the 30 nested programs | the called methods' code pasted into each composite | 0 → 10 of 26 | +0.38 (+0.10 to +0.58) | p = 0.002 |

- **The first edit does nothing.** 28 of its 30 edited programs are not
  nested and private, the group with the best undo rate. On their tasks
  about 12 of 24 should have worked at that rate; none did (chance
  5 × 10⁻⁸).
- **Reading the editor's answers shows why.** It put the save into the
  private method, so one composite call still saved several times. Or it
  put the save first in the public method that now only forwards, before
  the checks, so calls that fail were recorded too.
- **The stored data could not tell these apart.** None of the 528
  not-nested programs builds a composite from private state-changing
  calls, so "calls the public method" and "built from other
  state-changing calls" always went together.
- **Inlining works.** With every called method's code pasted in, each
  composite does its own work, and undo works on 10 of 26 programs. That
  is near the 45% that not-nested private programs reach on these tasks.
  The editor chose the state save about as often as on the originals (19
  and 18 of 26); it now worked 10 times out of 19.
- **Privacy is only a marker.** Renaming the attributes moves 1 success to
  3, and the interval is not above 0 by the rule fixed beforehand.

So the editor adds undo one way: it saves the whole state once in each
method that holds state-changing code, after that method's checks. That
works when each public method does its own work, and fails when a
composite works by calling other state-changing methods. Our writer's
copy-labelled programs are mostly the second kind, which is why they edit
worse. Its in-place programs, and the second round's programs, are mostly
the first kind.

Two things stay open:

- **The inlined programs are also longer**, since each composite repeats
  the checks it used to call. That difference is not separated from the
  composition.
- **The writers with correctness pairs (§7.7) rarely nest** (13% to 30% of
  their trials). But 60% to 86% of their trials are on not-nested programs
  with public state, where undo works 5% of the time. Since adding
  underscores barely helps, what else those programs lack is not
  identified.

### 7.9 A design the pipeline finds itself

Every history-suite gain rests on train samples drawn with a worked example
that we wrote, after a probe had shown which design the editor handles. So
a person chose the design that the pairs then favour. Here the editor's own
model writes the example instead (`scripts/reflect_example.py`). It is
shown plain-prompt programs of the train tasks, with the first change of
one sequence, the editor's attempt as a diff when it failed, and how many
of the change's hidden tests passed. It is asked for a short design rule
and a small example class for a made-up specification, naming no task,
class, change or undo. The first answer that parses and names none of
these is the hint. A dev gate comes before the collection (at least 15% of
hinted samples pass the initial checks). Then D's collection, pairs and
recipe are repeated with this hint in place of ours. The comparisons were
fixed beforehand. The primary one is the found-design writer against the
original writer, on programs that pass.

The first three answers named undo and were rejected. The fourth asks for
"a consistent state before and after any operation" so that operations can
be "rolled back", but its example is an ordinary in-place class, with
public attributes and no copy or record of operations. It passed the gate
(11 of 24 hinted dev samples pass).

The hint changed nothing that the editor rewards. In the train collection,
none of the 116 passing programs is a copy design (D's collection: 33 of
79). Hinted samples pass less often than plain ones (36% against 72%) and
edit no better (against the task's mean, −0.03 to +0.00). So the 97 pairs
(D: 83) hold no design difference to learn.

D's recipe on those pairs, with seeds 42, 43 and 44:

| Found-design writer, three seeds | Programs that pass | Per writer sample |
|---|---|---|
| − original writer (primary) | +0.01 (−0.07 to +0.10) | −0.00 (−0.05 to +0.05) |
| − D, same seeds | −0.36 (−0.54 to −0.20) | −0.13 (−0.30 to +0.02) |
| − prompted writer | −0.54 (−0.77 to −0.30) | +0.03 (−0.04 to +0.10) |

Each seed alone is level with the original writer (+0.03, +0.07, +0.00,
every interval including 0). None of their 189 passing eval programs is a
copy design, and they pass the initial checks less often than the original
writer (45% to 47% against 64% to 66%).

The mechanism of §7.8 accounts for this, checked after the results. The
found-design writers nest as often as the original writer (56% of trials,
the same), and almost never write programs that are not nested and keep
private state (5%, against 0%). Undo works in 8 of the 270 trials that
reach it. Over the 17 writers of §7.8, the share of such programs predicts
a writer's mean score along a line (correlation 0.86). That line predicts
0.38, 0.36 and 0.36 for the three seeds, and they score 0.40, 0.43 and
0.37.

So the pipeline did not find the design by itself. When it could not name
undo, the editor's model wrote a rule that points the right way and an
example that does not follow it. The person's choice of example in §7.1
therefore does real work: the method learns from a design difference put
into the samples, and here it did not create one. §7.8 names a target that
could be stated without undo (each public method doing its own work), but
it took probes on eval programs to find it.

### 7.10 One program, four designs

Every preference pair so far compares two different programs. Its label
mixes the design with everything else that differs between them, and with
the editor's luck. Here we hold the program and the luck fixed. We take
the original writer's passing programs on the train tasks, drawn without
our worked example, and rewrite each one mechanically, one design property
at a time, so that it still passes its checks and behaves the same. The
editor then does both change sequences on every version, with the same
seed for every version of a sequence (`scripts/counterfactual_pairs.py`,
`copy_counterfactual.py`, `commit_counterfactual.py`). Each comparison was
fixed before its run. All of this uses train tasks only.

The four versions, each built from the one before:

1. **Original**: the writer's program.
2. **Inlined, state private**: two standard refactorings, Inline Method
   (a public method that calls another state-changing method gets that
   method's code instead) and Encapsulate Field (an underscore on every
   state attribute). These give the program the two properties that went
   with success in §7.8.
3. **Copy-on-write**: all state in one dict, `self._state`; every public
   changing method starts with `new = copy.deepcopy(self._state)`, works
   only on `new`, and stores `self._state = new` last. This is the design
   of our worked example.
4. **One commit point**: a three-line private method,
   `def _commit(self, new): self._state = new`, and every store replaced
   by a call to it. Nothing else changes.

80 of 85 programs, on 15 of the 16 train tasks, got all four versions.

| Version | Mean changes before the first failure | Undo works, when reached | − original (95% over tasks) | Sign test |
|---|---|---|---|---|
| Original | 0.40 | 2 of 142 (1%) | | |
| Inlined, state private | 0.41 | 5 of 141 (4%) | +0.01 (−0.06 to +0.08) | 10 to 9, p = 1 |
| Copy-on-write | 0.66 | 25 of 155 (16%) | +0.26 (+0.11 to +0.43) | 30 to 4, p < 0.0001 |
| One commit point | **1.38** | **121 of 156 (78%)** | **+0.98 (+0.79 to +1.13)** | 68 to 1, p < 0.0001 |

The commit point against copy-on-write alone, the comparison fixed as
primary before its run, is +0.72 (+0.53 to +0.89; 59 programs to 4).

![The same programs in four versions, and the name control](../harness/results/figures/counterfactual_versions.png)

**The properties §7.8 found are markers, not causes.** Inlining and
private state do nothing on these programs. Copy-on-write helps, and on
the same program and seed, so the design itself makes the difference.

**What the commit point changes.** We read the editor's cached answers on
the copy and commit versions and asked, for each public method that works
on a copy, where the answer saves the state for undo:

| Version | Methods | Before a check that can raise | After the checks, before the store | After the store |
|---|---|---|---|---|
| Copy-on-write | 1,293 | 63% | 20% | 17% |
| One commit point | 2,162 | 7% | **91%** | 2% |
| The same, named `_set_state` | 1,914 | 6% | **84%** | 10% |

Only the middle place works: before the checks, calls that fail are
recorded; after the store, the new state is saved instead of the old one.
With copy-on-write alone the editor must choose, and it mostly chooses the
top of the method. With a commit point it puts the save in the one place
where the state is stored, and that is the right place. The copy table was
read after the copy labels, and the commit rewrite designed from it; the
commit labels and their table were planned before their run.

**It is the structure, not the word.** "Commit" is a word from
transactions, and it might tell the editor where a save belongs. So we
renamed the method `_set_state`, as a plain setter would be called, and
changed nothing else (the last row of the table above and of the figure).
The editor still adds undo in 110 of 153 trials (72%, against 78%), and
the setter version scores 1.31 changes against the commit version's 1.38:
−0.07 (−0.18 to +0.03), 14 programs to 21, p = 0.31. Against copy-on-write
alone it gains +0.64 (+0.41 to +0.87; 55 programs to 7), 89% of the commit
point's +0.72. The name may help a little (10% of the setter's saves come
after the store, against 2%), but the gain is the structure's.

So the editor's success at adding undo depends on two properties, and each
can be stated without naming undo: the state is changed on a copy, and it
is stored in one method, called last. A writer that wrote this way would
get a 14B editor to add undo to three quarters of its programs; the
original writer gets 1 in 70.

**Training on these programs (seed 42 so far).** D's recipe, on pairs of
the same program's versions:

| Writer | Pairs | Its passing eval programs | − original writer, programs that pass |
|---|---|---|---|
| Counterfactual: inlined and private against original, the editor deciding | 19 | all plain | +0.01 (−0.04 to +0.06) |
| Rule-paired: inlined and private always chosen | 85 | 65% of trials not nested and private (original 0%) | −0.01 (−0.08 to +0.07) |
| Copy pairs: copy-on-write against original, the editor deciding | 34 | none copy-on-write | +0.04 (−0.03 to +0.11) |
| Commit pairs: one commit point against original, the editor deciding | 69 | no commit point (0 of 87) | **+0.20 (+0.02 to +0.40)** |

The rule-paired writer learned the markers its pairs reward, and its
programs edit no better. Over the 17 writers of §7.8, the share of such
programs predicted a writer's score (correlation 0.86); with the rule-paired
writer the prediction is 0.75 and the score 0.32, and over 20 writers the
correlation falls to 0.76. The copy pairs did not teach the copy design at
all.

The commit pairs, the only ones whose chosen side carries the design that
works, gave the writer a gain as large as D's at seed 42 (0.50 against
D's 0.55; −0.05, −0.23 to +0.17), but not the design: none of its programs
has a commit point or is copy-on-write. It learned what D learned from the
writer's own programs instead. 99 of its 160 programs use `copy.deepcopy`
(D 79, the original writer none), mostly in getters that return a copy, and
it sits on the line of §7.8 (predicted 0.49, scored 0.50). Nor did it learn
the design and fail to carry it over: on the train tasks, the very prompts
of its pairs, 1 of its 128 samples has a commit point (dev tasks: 0 of 63),
although it ranks every training pair the right way round. So matched pairs
whose chosen side is a mechanical rewrite move the writer toward what the
chosen programs share at the surface: an underscore for the rule pairs,
copying for the commit pairs. They do not move it to the structure that
made the editor succeed.

**The commit point on new tasks.** A prompt carries the design where
training did not. The original writer, given our copy-on-write example
changed only so that the copy is stored through `self._commit(new)`, puts a
commit point in all 160 of its eval samples. On the 5 eval tasks where both
it and the copy-hinted writer have passing programs:

| Writer | Changes before the first failure | First change works | Whole sequence works | Undo works, when reached (every task with passing programs) |
|---|---|---|---|---|
| Original | 0.26 | 26% | 0% | 0 of 116 |
| Copy hint | 0.73 | 44% | 15% | 11 of 50 |
| Commit hint | **1.83** | **82%** | **45%** | **54 of 62** |

Commit hint − copy hint, fixed beforehand as the primary comparison:
+1.10 (+0.45 to +1.70); per writer sample over all 10 tasks, a sample that
fails the initial checks counting 0, +0.40 (+0.03 to +0.83). The cost is
correctness: 41 of 160 samples pass (original 92 of 158), and on 5 of the 10
tasks none does. There almost every program gets wrong the one method that
moves everything from one container into another and removes the source.
Without the hint the writer builds that method out of calls to its own
public methods, which is the design that defeats undo (§7.8); in one piece,
on a copy, the 7B writer gets it wrong. So the design that makes code easy
for the editor to change is one the writer can follow but not always write
correctly.

The gain on new tasks is not specific to the 14B editor. Phi-4, from
another model family and never used in training, edited the same stored
programs. With it, the commit hint's programs get 1.84 changes before
the first failure, against 1.21 for the copy hint's: +0.64 (+0.01 to
+1.20, 5 tasks, the primary test fixed beforehand), and +0.32 (+0.02 to
+0.66) per writer sample over all 10 tasks. It adds undo in 50 of 60
trials that reach it (the 14B: 54 of 62). The gain is smaller than the
14B's because Phi-4 gets further on the copy hint's programs (1.21
against 0.73); on the commit hint's it does as well (1.84 against 1.83).

The same holds on the controlled rewrites. Phi-4 edited the original,
copy and commit versions of 52 of the 80 train programs, with the same
sequences and seeds, before the run stopped at the report deadline:

| Version (52 programs) | Phi-4: changes before the first failure | Undo works, when reached | 14B: changes | Undo works, when reached |
|---|---|---|---|---|
| Original | 0.43 | 5 of 90 | 0.43 | 2 of 95 |
| Copy-on-write | 0.97 | 45 of 96 | 0.68 | 17 of 102 |
| Commit point | **1.36** | **71 of 96** | **1.43** | **83 of 103** |

Commit − copy with Phi-4, the primary test fixed beforehand: +0.38 (+0.22
to +0.58 over 15 tasks; 32 programs better, 10 worse, 10 tied; sign test
p = 0.0009), half the 14B's +0.75 on the same programs. The save table
says why. On the copy versions Phi-4 already saves the state after the
checks and before the store, the place that works, in 59% of methods (the
14B, on all 80 programs: 20%); with the commit point both editors do so in
most (83% and 91%).
So the commit point's effect belongs to the code, not to the editor that
labelled it, and it helps most the editor that finds the right place
least often by itself.

An example restructured so that each check and change is a
private helper on the copy, which composites can reuse before one commit,
did not fix this: on the train tasks every one of its 256 samples has a
commit point, but 25 pass, against 40 with the first commit hint, so by
the gate fixed beforehand it was not evaluated.

**The design stays in the prompt.** Can the writer learn the design from
its own programs, where pairs of rewrites did not teach it? We fine-tuned
it (the correctness-only recipe) on the 40 commit-point programs it wrote
with the hint on the train tasks that pass the initial checks, each with
the plain prompt. Without the hint it then writes a commit point in none
of its 158 eval samples, and in none of its 127 samples on the train tasks
whose prompts it was trained on (dev tasks: 0 of 64). It gains nothing over the original writer
(+0.07, −0.02 to +0.16, on programs that pass; 0.00 per writer sample),
and passes the initial checks less often (51% against 64%). A little of
the surface moved: 17% of its trials are on programs with all state
private and no nesting (original: none), and undo works in 5 of 102. At
this scale, neither pairs of rewrites nor the writer's own programs move
the structure into the weights; only the worked example carries it.

## 8. Discussion

**What the results say.** On the original testbed, preferences from
later-edit outcomes do not train a writer whose code is easier to change.
The reason is not a training detail: more pairs, a different learning
rate and removing comments change nothing. The editing outcomes of the
writer's own programs are dominated by the editor's randomness. What is
left is specific to how one change's edge case meets one program, not a
design property that recurs across tasks. Training fits those labels and
learns nothing that transfers.

On the history suite the method works, with a cost. Two things made the
difference:

- **Tasks where the program decides the outcome.** Undo after composite
  operations is easy for some designs and nearly impossible for the
  editor otherwise.
- **Training samples that differ in design.** The worked example gave
  them that difference.

Then the editing outcomes carry a preference that transfers to held-out
tasks, and a matched control rules out imitating the programs as sampled.
Imitating only the programs the editor preferred does as well as DPO+NLL
(§7.3, one seed): the preference works through the editor's choice of
programs, not the contrast with the rejected ones, so fine-tuning on the
editor's pick of each pair is enough. Two steps
were needed beyond the original method. Plain DPO couldn't move the writer
toward programs it would rarely write itself, and adding the NLL term
could. Too much training made the writer adopt the preferred programs'
style but lose correctness. The setting chosen on dev keeps most of it,
but not all. The gain does not come from the editor sharing the writer's
model family. Phi-4, from another company and never used in training,
gets further on the trained writers' programs by about as much, and the
two editors agree on which programs are easy (§7.6). Nor does it come from
one lucky collection: two fresh collections give a gain too (§7.7). But
they give about half as much, so the size of the first round's gain owes
a good part to the programs and trials it happened to be trained on.
Training on all three collections at once makes the gain steadier across
seeds, but not larger.

What training adds beyond the worked example is narrower. On programs that
pass, the original writer shown the example does at least as well (§7.3).
Training reaches about that level without the example at test time, with
fewer failing samples, and through in-place programs the editor handles
better (with all three seeds, the third tested in advance), not through
the design the example shows. Since we wrote the example, the
method has so far learned roughly what we told it, in a different form.
Foresight (§7.4) tried to replace what we told it with the future changes
themselves, and failed its gate: knowing the changes did not give the
writer programs the editor handles better. A second round on the writer's
own plain-prompt samples (§7.5), with no example in its new pairs, did
help. Over three seeds, its programs that pass reach the prompt's level,
and per writer sample it is ahead of the prompt by about 0.17 changes:
clear against the planned 16-sample control, borderline against one with
twice the samples, and not confirmed with the second editor. So training on the editing outcomes of the writer's own
programs probably adds something the example alone does not: the
example's design benefit without most of its failing samples. It does not
find a design better than the one we wrote. Nor does it find one by
itself: with an example written by the editor's own model, the samples hold
no copy designs and the trained writer gains nothing (§7.9).

**What the editor responds to.** §7.8 makes the preference concrete. The
editor adds undo in one way: it saves the whole state in each method that
holds state-changing code. That works only when each public method does
its own work, and fails when a composite calls the class's other
state-changing methods. Inlining those calls gives undo on 10 of 26
programs that got it on none. The writers that gain most write programs of
the first kind more often. The copy design in the worked example is one
way to get there. But our writer's copy programs mostly call other
state-changing methods from their composites, which the editor cannot
make undoable. So the editing outcomes reward a property of the program's
structure, not the design we named.

§7.10 tests that on train programs, with the program and the editor's
seed held fixed, and corrects it. Inlining and private state are markers:
given to the same programs, they change nothing. What the editor needs is
two properties together: the state is changed on a copy, and stored in
one method, called last. Then it puts its save in the one place that
works, and adds undo in 78% of trials, against 1% for the same programs
as the writer wrote them. Neither property names undo, and the method's
name does not matter. Nor is it one editor's habit: Phi-4, from another
family, also does better with the commit point on the same programs. It
gains less because it more often finds the right place on copy programs
by itself.

**Teaching a design.** Knowing the design that works did not make it
trainable by our recipe. Pairs that differ only in it, the editor
deciding, gave a writer that gains about as much as D but writes no
commit points, even on its own training prompts. What moved was what the
chosen programs share at the surface: `copy.deepcopy` in getters, as the
rule pairs moved the writer to underscores. DPO on matched pairs rewards
the tokens that differ, and a structure spread over a whole class is not a
few tokens. Plain fine-tuning on 40 of the writer's own commit-point
programs did not teach it either (none in 158 eval samples, nor in 127 on
its own training prompts). A worked example moved the writer at once, and on new tasks
the editor then adds undo to almost every program that passes. Its limit
is the 7B writer's correctness on the composite methods the design asks it
to write in one piece.

**What the original result does not say.** It does not say that
maintainability cannot be learned from downstream outcomes. Three
conditions failed there, and each points to what a testbed needs. The
history suite meets the first two in a narrow way. Design variety comes
from an example shown to the writer, not from larger tasks. The tasks are
built around undo, and the editor prompt asks it to build on the design:

1. **Programs that differ in design.** A 7B writer's passing programs for
   a 50-line task are nearly the same program. Larger tasks with real
   design freedom (a few hundred lines, several interacting components)
   would give the editor something to respond to.
2. **An editor that works within the existing design.** Our editor
   rewrites whole files and solves each change its own way. When told to
   build on the program's design, it does, and design then decides
   outcomes (4 of 6 against 0 of 6 on undo). The 14B model could not use
   patch or outline formats well; a stronger editor might.
3. **Enough reliability per program.** Per-program noise is not fatal
   when every pair is used, but our editing budget gave a reliability of
   0.18; 20 trials per program instead of 6 would have reached only 0.40,
   at more than three times the 72 GPU-hours.

**The diagnostic gate.** The checks in §5.1 cost one dev collection
(about 5 GPU-hours) and predicted every null result that followed. We
recommend running them on any later-outcome testbed before collecting
training data: a program share of at least 25% and held-out headroom
above 0.3.

**Limitations.**

- **Scope:**
  - one writer and one hardware budget, with small self-contained tasks;
  - one editor on the original testbed;
  - on the history suite, a second editor (Phi-4) that needed three
    settings for how its replies are read.
- **Seeds:** on the original testbed, three training seeds of our writer
  (+0.02, +0.06 and +0.00 against the original writer, no interval
  excluding 0) and three of each trained baseline; the means over seeds
  were computed after the results, and the task bootstrap does not include
  seed-to-seed variation.
  Three on the history suite, whose gains range from +0.24 to +0.45.
- **Selection:** up to 8 passing programs per task are edited, rather
  than a single unselected attempt.
- **Noise control:** it uses a static signal (MI), whose learnability may
  differ from that of a real design signal.
- **The history-suite result rests on:**
  - 8 to 10 eval tasks with one trial per sequence;
  - training data sampled with a worked example that a person wrote. With
    an example written by the editor's model instead, there was no gain
    (§7.9);
  - one train collection for the first round's three seeds. Two fresh
    collections give about half its gain (+0.12 and +0.16) and nothing per
    sample, with one seed each, and all three together give +0.17 with
    three seeds;
  - learning rate and epochs chosen on 4 dev tasks under a rule revised
    once, still on dev only;
  - a mechanism identified for one property only (§7.8). Composites built
    from other state-changing calls block undo, which we confirmed by
    editing programs. Why the programs with public state also fail is
    open, and that property separates the writers too;
  - an 11- to 22-point loss in initial correctness (16 to 26 points for
    the second round and the writers trained on new collections). Per
    sample, the first round's gain over the original writer is clear for
    one seed of three;
  - no gain over the worked example given at eval time, on programs that
    pass (one seed level with it, two below); per sample, a gain over it
    for one seed of three, and not for the seed whose test was fixed in
    advance. Averaged over the three seeds the per-sample gain is +0.16
    (+0.01 to +0.34), but that average was computed after the results,
    and against a prompted control with twice the samples its interval
    reaches below 0 (+0.15, −0.02 to +0.35);
  - a second training round at a setting that failed the dev rule (9 to
    12 passing dev programs, where the rule asks for 20);
  - a per-sample gain over the prompt that comes from the pass rate, not
    from better programs. Its interval starts at 0 against the 32-sample
    prompted control and includes 0 with the second editor;
  - one seed of the writer fine-tuned on the editor's chosen programs
    (§7.3).
- **The rewritten programs (§7.10) rest on:**
  - 80 train programs of 15 tasks, the original writer's, rewritten by
    code, so the versions are as alike as code can make them but not as
    varied as programs a writer would write;
  - two editors, the 14B and Phi-4, and Phi-4 on 52 of the 80 programs
    (its run stopped at the report deadline) and without the
    inlined-and-private and setter versions;
  - a commit rewrite designed after reading the editor's answers on the
    copy versions (its labels and comparisons were fixed before its run);
  - one seed of each writer trained on the rewrites (seeds 43 and 44,
    planned, were not run before this report's deadline), and a commit
    hint that only one writer was given.

## 9. Conclusion

We implemented training a code writer on later-edit outcomes end to end.
On the original testbed, against four matched controls on held-out tasks,
none of the five writers changes how far a fixed editor gets, with three
training seeds for each trained method. The editing
labels there are 95% editor randomness. A label-noise control with a known
learnable signal shows that noise of this kind and size would not by
itself stop DPO when every pair is used, yet with every pair the editing
labels still teach nothing that carries over to new tasks. The bottleneck
was the testbed's signal, not the training method.

On a testbed where the program's design decides whether undo can be
added, and with training samples that differ in design, the same pipeline
with an NLL term gives a writer whose held-out programs the editor
changes further. With three training seeds, that is +0.24, +0.43 and
+0.45 changes before the first failure against the original writer, and
+0.22, +0.41 and +0.41 against fine-tuning on the same programs without
the editing outcomes. The cost is 11 to 22 points of initial correctness.
Fine-tuning only on the programs the editor preferred gives the same gain
at one seed (+0.28 over the unselected programs) with a smaller cost, so
the editing outcomes work by choosing which programs to imitate. The worked example the
training samples were drawn with, given at eval time instead, does at
least as well on programs that pass, but only through one design and with
most of its samples failing. A second round of training on the writer's
own samples, drawn without the example, raises the gain to +0.56 to +0.64
with three seeds. On programs that pass, that is level with the example,
not beyond it. Per writer sample, it is ahead of the example, because
twice as many of its samples pass, but against the larger control only
borderline. An editor from another model family, never used in training,
confirms the gains over the original writer (+0.68 and +0.28 over three
seeds for the second and first rounds). It does not confirm the
per-sample lead over the example. Two fresh train collections confirm
that the first round's recipe gains over the original writer, but by
about half as much (+0.15 over both), so its size depends on the
collection it is trained on. Trained on all three collections at once, it
gains a steady +0.17 over three seeds: more pairs make the gain more
reliable, not larger. Controlled edits of programs show what the editor
rewards. Undo works when each public method does its own work, and fails
when a composite calls the class's other state-changing methods: inlining
those calls takes undo from 0 to 10 of 26 programs. Our writer's
copy-labelled programs are mostly built the second way, which is why they
edit worse than its in-place programs. When the editor's own model writes
the worked example instead of us, the example carries no such design and
the trained writer gains nothing over the original (+0.01 on programs that
pass, over three seeds). The gains depend on a person choosing the design
that the training samples are drawn with.

Rewriting the same train programs one property at a time, with the
editor's seed fixed, shows that inlining and private state are markers,
not causes. What works is changing the state on a copy and storing it
through one method, called last: the editor then adds undo in 121 of 156
trials, against 2 of 142 for the same programs as written, whatever the
method is called. A second editor from another model family, Phi-4, also
does better with it, on the same programs (+0.38) and on new tasks
(+0.64), so the effect belongs to the code. A worked example carries that
design to new tasks (+1.10 changes over our first example), and neither
pairs of rewrites nor the writer's own programs teach it.

## Reproducibility and artifacts

- Code, tasks, configs and the CPU test suite: this repository
  (`harness/`, CI in `.github/workflows/tests.yml`).
- Every preference pair: `harness/data/` (`train-v1`, `pairs-karin-v1`,
  `label-noise-v1`, `editing-all-v1`, and `history-v1` for the history
  suite), with manifests and provenance.
- Results pages: `harness/results/` (one per method, the comment
  ablation, `diagnostics.md` with every probe and control and their
  reproduce commands, `hist2_eval.md` for §7.1 to §7.3 and §7.5, `foresight.md`
  for §7.4, `hist2_second_editor.md` for §7.6, `hist2_fresh.md` and
  `partial_credit.md` (the cluster run) for §7.7, `undo_mechanism.md` for
  §7.8, with `scripts/nesting_probe.py`, `scripts/undo_designs.py` and the
  probes' variants, trials and edited programs; `hist2_reflect.md` for
  §7.9, with `scripts/reflect_example.py`, `scripts/reflect_mechanism.py`
  and `results/reflect/`; `counterfactual/` (every rewritten program, its
  labels and the scripts that made them) and `commit_point_eval.md` for
  §7.10, with `scripts/counterfactual_pairs.py`,
  `scripts/copy_counterfactual.py`, `scripts/commit_counterfactual.py`,
  `scripts/editor_counterfactual.py` and `scripts/chosen_programs.py`); figures in
  `harness/results/figures/` (`scripts/report_figures.py`, and
  `scripts/new_approach_figures.py` for the history-suite and partial-credit
  figures).
- The history suite: tasks and the record of every decision in
  `harness/tasks/HISTORY_SUITE.md`; its design probe in
  `harness/results/design_probe/hist_cargo_holds/`. Its results were
  collected with the files of six tasks (coin_vaults, grain_silos,
  rehearsal_setlists, server_racks, mail_bins, wine_cellar) as they were
  before commit c066f99, which later added Usage sections to their
  reference and bug files. The models never see those files, but stored
  results are keyed by a hash of every task file, so reading them back
  needs `git checkout c066f99^ -- harness/tasks/<task>` for those six.
- Running log of all experiments, settings and costs:
  `docs/progress_report.md`.

## References

- Abdin, M., et al. (2024). Phi-4 Technical Report. arXiv:2412.08905.
- Askell, A., et al. (2021). A General Language Assistant as a Laboratory
  for Alignment. arXiv:2112.00861.
- Chen, J., et al. (2026). SWE-CI: Evaluating Agent Capabilities in
  Maintaining Codebases via Continuous Integration. arXiv:2603.03823.
- Cox, B., & CodeRhapsody (2026). Training Superhuman Software Architects:
  A Proposal. https://www.coderhapsody.ai/docs/superhuman-architecture
- Dettmers, T., et al. (2023). QLoRA: Efficient Finetuning of Quantized
  LLMs. NeurIPS 2023. arXiv:2305.14314.
- Orlanski, G., Roy, D., Yun, A., Shin, C., Gu, A., Ge, A., Adila, D.,
  Roberts, N., Sala, F., & Albarghouthi, A. (2026). SlopCodeBench:
  Benchmarking How Coding Agents Degrade Over Long-Horizon Iterative
  Tasks. arXiv:2603.24755.
- Pang, R. Y., et al. (2024). Iterative Reasoning Preference Optimization.
  NeurIPS 2024. arXiv:2404.19733.
- Patel, S., et al. (2026). Is Agent Code Less Maintainable Than Human
  Code? arXiv:2606.21804.
- Qwen Team. Qwen2.5-Coder-7B-Instruct and Qwen2.5-Coder-14B-Instruct.
  Model cards, https://huggingface.co/Qwen.
- Rafailov, R., et al. (2023). Direct Preference Optimization: Your
  Language Model is Secretly a Reward Model. NeurIPS 2023.
  arXiv:2305.18290.
- Sivapiran, S., & Uddin, G. (2026). Reward-Free Code Alignment from
  Pretrained or Fine-Tuned LLM: Unpacking the Trade-offs for Code
  Generation. FSE 2026. arXiv:2606.28998.
- Snell, C., Klein, D., & Zhong, R. (2022). Learning by Distilling Context.
  arXiv:2209.15189.
- Wang, Z., et al. (2025). MaintainCoder: Maintainable Code Generation
  Under Dynamic Requirements. NeurIPS 2025. arXiv:2503.24260.
- Yao, F., et al. (2025). Training Language Models to Generate Quality
  Code with Program Analysis Feedback. arXiv:2505.22704.
