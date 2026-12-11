# Rough project task list

This is a  rough list of tasks we need to complete and is definitely subject to change.
## 1. Pipeline (done)


- [x] **Harness** — Built the pipeline in `harness/`: loading tasks, calling
  the models, running code in a sandbox, the editor loop, scoring and
  building preference pairs. Runs can stop and resume without repeating work.
- [x] **Harness tests** — Tests for every part of the harness, including a
  full run with a fake model.
- [x] **Editor fix** — Stopped the editor from repeating the same reply until
  it runs out of turns.
- [x] **Task-writing guide** — Instructions for writing a task, in
  `harness/tasks/README.md`.
- [x] **Task rules in the harness** — Every task must have the required
  planted bugs and use change types from the agreed list; eval-only change
  types can't appear in training or dev tasks.

## 2. Tasks (target: Oct 23)

- [x] **Agree on the task list** — Write a one-line idea for each of the 60
  task families and assign them to people.
- [x] **Assign splits** — Put each family in train (36), dev (8) or eval (16),
  keeping close variants in the same split.
- [x] **Agree on change types** — The list of change types and which are
  eval-only (in `configs/base.yaml`).
- [x] **8 Dev Tasks** — Needed first for the calibration
- [x] **36 train tasks** — Each passes `validate-tasks` and the writer check.
- [x] **16 eval tasks** — Three changes per sequence, and every sequence uses
  at least one eval-only change type. All 60 are documented in
  `harness/tasks/FAMILIES.md`.

## 3. Real model setup and calibration 

- [x] **Real-model config** — `configs/rtx5070_pc.yaml`: the 7B writer and
  the 14B editor, both 4-bit in Ollama. The team moved from the planned
  RTX 5090 to an RTX 5070 (12 GB).
- [x] **Set up the RTX 5070** — Models installed; check the harness runs
  end to end with the 14B editor (`configs/rtx5070_editor_probe.yaml`).
- [x] **Calibrate on dev tasks** — Tune the editor budget, the editor's turn
  history and the writer temperature until programs pass often enough and
  the editor's results spread out (some changes succeed, some fail).
  Results in the README, "2026-11-01: settings frozen".
- [x] **Measure time per editing step** — Check the ~110 GPU-hour estimate.
  47 s per step on average; about 25 hours for the train tasks.
- [x] **Choose the pairing settings** — Pick the preference rule and pairing
  mode that give enough pairs (target 100–300). weak_dominance, all_pairs,
  at most 8 per task, a gap of at least 2 changes.
- [x] **Freeze the settings** — Commit the final config and stop changing it
  before collecting training data. `configs/rtx5070_train.yaml`.

## 4. Training data 

- [x] **Collect editing runs** — Run the full pipeline on the train tasks.
- [x] **Build preference pairs** — Check how many usable pairs we get and how
  often repeated runs agree. Every pair is in `harness/data/`; how often
  repeated runs agree is in `harness/results/diagnostics.md`.
- [ ] **Review a sample of pairs** — Read some winning and losing programs to
  make sure winners are really better code, and don't win because of
  comments that hint to the editor. (Comments: only 14 of the 256 edited
  train programs have any, and the comment ablation shows the editor does
  as well without them; `harness/results/nocomments_eval.md`.)

## 5. Training 

- [x] **Training code** — DPO training of the writer with QLoRA adapters
  (our own loop with PEFT instead of TRL): `harness/src/harness/train_dpo.py`,
  served through `scripts/merge_lora.py` and llama.cpp (README, "Serving the
  trained writer").
- [x] **Training tests** — The loss, which tokens are scored, the training
  order, that only the adapters change and that the reference model stays
  fixed, on a tiny random Qwen2 model on the CPU
  (`harness/tests/test_train_dpo.py`). The torch tests are skipped without
  the training extras, so CI skips them; the file's header shows how to run
  them in a CPU-only venv.
- [ ] **Choose training settings on dev tasks** — Learning rate, number of
  passes over the data, and DPO's beta. Learning rate done: 2e-5 over 5e-5
  (`harness/results/dpo2_dev.md`, `harness/results/dpo3_dev.md`); passes (2)
  and beta (0.1) not varied yet.
- [x] **Train our writer** — Later-edit training, with several random seeds.
  Three seeds (dpo3 seeds 42, 2 and 3): `harness/results/dpo3_eval.md`; on
  the history suite, three seeds each of D and the second round
  (`harness/results/hist2_eval.md`). D's recipe on two fresh train
  collections gains about half as much, and on all three together a
  steady +0.17 over three seeds (`harness/results/hist2_fresh.md`). Adding
  correctness pairs brings the pass rate back but shrinks the gain to +0.06
  (same file).
- [x] **Maintainability prompt** — Write the baseline prompt that asks for
  clean, maintainable code (otherwise identical to the normal prompt).
  `harness/prompts/writer_maintainable_v1.md`.
- [x] **Correctness-only baseline** — Fine-tune the writer on its own programs
  that pass the initial tests. Training code `harness/src/harness/train_sft.py`
  and data `scripts/sft_programs.py` (the 201 passing programs of the 28 tasks
  our pairs come from), dpo3's settings; config
  `harness/configs/rtx5070_eval_sft.yaml`. Results:
  `harness/results/sft_eval.md`.
- [x] **Static-ranking baseline** — Train the writer to prefer programs with
  a higher Radon maintainability score (Radon settings chosen on dev tasks).
  Pairs from `scripts/static_ranking.py`, matched to our training file by
  `scripts/match_pairs.py` (same 28 tasks and 160 pairs) and trained with
  dpo3's settings; config `harness/configs/rtx5070_eval_radon.yaml`.
  Results: `harness/results/radon_eval.md`.

## 6. Evaluation 

- [x] **Evaluation code** — Matched plans, all main outcome measures, all-generated
  and initially-correct populations, phase-separated costs, comment/source/edit-size
  descriptions, dashboard and verified saved-only reports. The five-condition
  template records three training checkpoints per trained method separately.
  Real container smoke/isolation and Linux/Python 3.11 tests passed. See
  `harness/docs/evaluation-coverage.md` for the proposal checklist and limits.
  Actual trained-model evaluation remains separate work. Optional checkpoint summaries
  retain individual seeds and condition uncertainty on the observed checkpoint set.
  New runs freeze a planned checkpoint roster so missing methods/seeds are detectable.
  A separate paired analysis compares editing on aligned parents that both initially pass.
  See `harness/docs/evaluation-refinements.md` for commands and limitations.
- [x] **Run all five methods** — Original model, maintainability prompt,
  correctness-only, static ranking and ours, on the held-out tasks with the
  same editor and budget. All five done, three seeds per trained method:
  `harness/results/base_writer_eval.md`,
  `harness/results/maintainability_prompt_eval.md`,
  `harness/results/dpo3_eval.md`, `harness/results/radon_eval.md`,
  `harness/results/sft_eval.md`.
- [ ] **Report the main numbers** — Fraction of changes completed before the
  first failure, how often the first version works, how often a whole
  sequence succeeds, how often old behavior breaks, and the cost (tokens and
  time).

## 7. Experimental variations 

- [x] **Comments removed** — Rerun the evaluation with comments and
  docstrings removed before the editor sees the code
  (`editor.view_transform: strip_comments`, `collection/view.py`). Done for
  all five writers: no result changes. `harness/results/nocomments_eval.md`.
- [ ] **Comment density** — Reporting code supports all generated and initially
  correct programs; collect and interpret the actual methods' results.
- [ ] **Size-matched check** — A saved-only sensitivity tool now records matching
  rules and family exclusions; freeze and apply the rule to the actual method results.
- [ ] **Shorter or fewer editing runs** — Train with pairs from 1 change
  instead of 2, and from 1 repetition instead of 3, to see if the cheaper
  signal works as well.
- [x] **Second editor (stretch goal)** — Evaluate with a different, non-Qwen
  editor. DeepSeek-Coder-V2-Lite was too weak (12% of first changes against
  the 23% rule). Phi-4 passed (33%) and edited all eight history-suite
  writers. The trained writers' gains over the base writer hold (second
  round +0.68, D +0.28 over three seeds); the per-sample lead over the
  prompt is not confirmed. `harness/results/hist2_second_editor.md`.
- [x] **Diagnostics** — Headroom, label stability, variance of trial scores,
  dpo3's implicit reward on held-out pairs and the features of winners
  (`scripts/diagnostics.py`, `scripts/implicit_reward.py`,
  `scripts/winner_features.py`). The labels are 95% editor randomness on
  the current tasks: `harness/results/diagnostics.md`.
- [x] **Editor-temperature probe** — Dev tasks re-edited with the editor at
  0.2 instead of 0.7 (`configs/rtx5070_pc_editor_t02.yaml`). It does not
  help: program share 1% (0% to 16%), held-out headroom −0.00.
  `harness/results/diagnostics.md`.
- [x] **Patch-editor probe** — Dev tasks re-edited by an editor that sends
  SEARCH/REPLACE edits instead of whole files
  (`configs/rtx5070_pc_editor_patch.yaml`, `models/patch.py`). The 14B
  editor handles the format poorly (whole sequence 25% against 53%), and
  the program share is again 1% (0% to 16%).
  `harness/results/diagnostics.md`.
- [ ] **Testbed pilot (proposed)** — A few bigger dev tasks with design left
  open and an editor that works within the existing code (a stronger
  editor, or edits of one function at a time), checked with the
  diagnostics before any more training. See the progress report's open questions, and the test
  checks proposed in `docs/wallet_pair_pilot/testbed.md`.

## 8. Analysis and write-up 

- [ ] **Generalization** — Compare results on familiar and eval-only change
  types, and on new task families.
- [ ] **Error analysis** — Sort failed changes by cause: task too hard, bug in
  the first program, editor mistake, unclear test, or infrastructure.
- [x] **What the editor rewards (history suite)** — Undo fails when a
  composite method calls the class's other state-changing methods; three
  controlled edits of programs (rename, private state, inlining) show it,
  inlining taking undo from 0 to 10 of 26 programs.
  `harness/results/undo_mechanism.md`.
- [x] **A design the pipeline finds itself** — The editor's model writes
  the worked example instead of us; D's collection and recipe repeated
  with it, three seeds. No gain over the original writer (+0.01): the
  example it wrote has no usable design. `harness/results/hist2_reflect.md`.
- [x] **One program, four designs** — The same 80 train programs rewritten
  by code (inlined and private, copy-on-write, copy-on-write with one
  commit method) and edited with the same seeds. Inlining and privacy do
  nothing; copy-on-write lifts undo from 2 of 142 to 25 of 155 trials; the
  commit method lifts it to 121 of 156. `harness/results/counterfactual/`,
  final report §7.10.
- [x] **Commit point: name control, commit hint, commit-pair writer** —
  The commit-pair writer gains +0.20 over the original writer (+0.02 to
  +0.40) but writes no commit points, even on its own training prompts
  (1 of 128). The commit hint gets undo in 54 of 62 eval trials and 1.83
  changes against the copy hint's 0.73, but only 41 of 160 samples pass.
  Name control done: renamed `_set_state`, the method keeps 89% of the
  commit point's gain (−0.07 against `_commit`, −0.18 to +0.03), so it is
  the structure, not the name. Hint distillation done: fine-tuned on 40
  of its own commit-point programs, the writer writes none on the eval
  tasks (0 of 158) and gains nothing (+0.07, −0.02 to +0.16), so the
  design stays in the prompt; on its own train prompts it writes none
  either (0 of 127). Helper hint: failed its gate (25 of 256 train samples
  pass, against 40), so not evaluated. Second editor done: with Phi-4 the
  commit point helps on the same train programs (+0.38, +0.22 to +0.58,
  52 of the 80 programs before the deadline) and on the eval tasks
  (+0.64, +0.01 to +1.20), about half the 14B's gain, because Phi-4 does
  better on copy programs by itself (progress report,
  "Commit-pair writer seed 42", "Commit hint", "Name control", "Hint
  distillation", "Second editor on the commit point";
  `harness/results/commit_point_eval.md`).
- [x] **SFT on the editor's chosen programs** — D without its preference
  term: supervised fine-tuning on the chosen program of each of D's 83
  pairs (74 of them copy designs), hist2_sft's recipe. +0.28 over the
  correctness-only writer (+0.08 to +0.54), and D gets no more (−0.04,
  −0.21 to +0.09): the preferences work through which programs are
  imitated. Seed 42 only (`harness/results/hist2_eval.md`, final report
  §7.3).
- [ ] **Counterfactual and chosen-program writers, seeds 43 and 44** —
  Dropped for the report deadline (progress report, "Restart and report
  deadline").
- [x] **Plots** — `scripts/report_figures.py` draws the five methods, the
  variance split, the label-noise control and the held-out editing pairs
  into `harness/results/figures/` (PNG and SVG).
- [x] **Reproduction instructions** — README "User guide" walks one
  experiment from collection to comparison; every config and script header
  has its usage, and `harness/docs/units.md` lists every module and script
  with its tests.
- [x] **CI** — Run the CPU tests automatically on GitHub
  (`.github/workflows/tests.yml`).
- [ ] **Release the adapters** — Publish the trained writer's adapters.
- [x] **Final report** — Research question, methods, results and limitations:
  `docs/final_report.md` (2026-12-10), course version in `docs/overleaf/`.
- [ ] **Final presentation**
