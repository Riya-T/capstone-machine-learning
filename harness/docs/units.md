# Code units and their tests

Each code unit of the harness, what it does, and where it is tested. Paths
are relative to `harness/`. Run every test from `harness/` with `uv run pytest -rs`; `-rs`
lists each skipped test and the reason. `--slow` adds the slow tests (full
collection, task validation, stress tests).

## Layout

```
harness/
  src/harness/           the package
    config.py              shared: settings
    registry.py            shared: tasks and writer prompts
    store.py               shared: results store
    models/                talking to models (backends, parsers, edit formats)
    sandbox/               running generated code (runner, apptainer, evaluator)
    collection/            preference-data collection (editor, collect, scorer)
    train_dpo.py, train_sft.py, dpo_sweep.py, datasets.py, foresight.py
                           training the writer and the data it trains on
    evaluation/            held-out writer comparison (plans, exports, reports)
  scripts/               standalone analysis and data-building scripts (table below),
                         plus the Slurm jobs for the Nexus cluster (*.sbatch)
  tests/                 mirrors src/harness/; scripts/ for the scripts; integration/
                         for multi-module tests
    data/tasks/            the example task the tests run on
  configs/               base.yaml and one variant per experiment (each header says what for)
  prompts/               writer and editor prompt templates
  tasks/<task_id>/       one directory per real task; its split is in task.yaml
  data/                  the tracked preference pairs and training files, with manifests
  results/               result pages and figures
  fixtures/mock/         mock writer and editor answers
  docker/sandbox/        sandbox image
  docs/                  this file and the other guides
  runs/                  results store (gitignored)
```

The scripts are kept separate from the package because each answers one
question about stored results; they read the store and configs through the
package and never write results the package depends on.

## Shared modules (`src/harness/`)

| Unit | Description | Unit tests |
|---|---|---|
| `config.py` | Loads experiment YAML (with `extends`) into frozen, strictly validated settings, and hashes them for keying results. | `tests/test_config.py` |
| `registry.py` | Loads and checks task directories (splits, sequences, references, test sets, leak checks, change kinds and eval-only kinds, required planted bugs) and builds the writer prompt from writer-visible files only. | `tests/test_registry.py` |
| `store.py` | SQLite results store (`harness.sqlite`) plus content-addressed program blobs: run logging (git commit, config), write-once records, resume points, result keys, and the model-call cache. | `tests/test_store.py` |
| `__main__.py` | Command line: `collect`, `validate-tasks`, `report` (all `--config`), with progress logging, and the `evaluate*` commands of `evaluation/cli.py`. | `tests/integration/test_end_to_end.py`, `tests/evaluation/test_cli.py` |

## Training and data (`src/harness/`)

| Unit | Description | Unit tests |
|---|---|---|
| `train_dpo.py` | QLoRA DPO training of the writer on preference pairs (4-bit base, LoRA on every linear layer, the vocabulary head only on completion positions), with an optional NLL term on the chosen program (`--nll-weight`). | `tests/test_train_dpo.py` |
| `train_sft.py` | The same QLoRA setup with the plain supervised loss, for the correctness-only, distilled and chosen-program writers. | `tests/test_train_sft.py` |
| `dpo_sweep.py` | Prepares and tracks reproducible, dev-only DPO setting sweeps on the history suite. | `tests/test_dpo_sweep.py` |
| `datasets.py` | The tracked datasets in `data/`: adding files with a manifest (hashes, provenance), validating pairs, merging. | `tests/test_datasets.py` |
| `foresight.py` | Shows the writer a task's later change requests (the foresight hint) and finds programs that implement a later change early. | `tests/test_foresight.py` |
| `collection/view.py` | What the editor sees of a program (`editor.view_transform`, e.g. comments stripped). | `tests/collection/test_view.py` |
| `collection/source.py` | The provenance recorded on every preference pair. | `tests/collection/test_source.py` |
| `collection/partial_credit.py` | Partial credit for a failed editing step from its hidden-test counts. | `tests/collection/test_scorer.py` |
| `models/outline.py` | The outline view and function-level edits (`editor.edit_format: functions`). | `tests/models/test_outline.py` |

## Models (`src/harness/models/`)

| Unit | Description | Unit tests |
|---|---|---|
| `backends.py` | One model interface, `generate(prompt) -> text`: an OpenAI-compatible HTTP backend, a deterministic mock, a replaying call cache, and seed derivation; calls after the first in a trial get their own seed (`call_seed`). | `tests/models/test_backends.py` |
| `parser.py` | Turns a model answer into program files; strict about labels, paths, duplicates and ambiguity, and reports truncation and malformed output separately. A subset mode and `prose_lines` serve editor replies. | `tests/models/test_parser.py` |
| `patch.py` | SEARCH/REPLACE edits for `editor.edit_format: search_replace`: finds each edit's file (name line, fence label, or the only file), applies the edits in order and all or nothing, exact match first and then ignoring trailing whitespace, and refuses missing, ambiguous or whole-file replies with a message for the editor. | `tests/models/test_patch.py` |

## Sandbox (`src/harness/sandbox/`)

| Unit | Description | Unit tests |
|---|---|---|
| `runner.py` | Runs programs and tests in an isolated Docker container (no network, no image pulls, read-only, memory, CPU, process, file-size and time limits) and always cleans up; OOM is detected from the container's own cgroup counter or Docker's flag, and an unexplained SIGKILL is an infra error. Containers carry the `harness.sandbox` label. `make_runner` picks Docker or Apptainer from `execution.sandbox_runtime`. | `tests/sandbox/test_runner.py` (marked `docker`) |
| `apptainer.py` | The same runner on Apptainer, for hosts without Docker (the Nexus cluster): user-namespace mode, no network, no capabilities, read-only image and `/work`, no host paths, `/dev/shm` read-only, no `/sys`, Docker's environment; per-run process limit (`pids_limit`), memory per process (`ulimit -v`; a MemoryError with an exit other than 1 is `oom`), file size and time. A timeout kills the whole process tree, Apptainer's squashfuse helper included. The image id is `apptainer:sha256:<SIF hash>`; a start-up probe refuses to run if any isolation is missing. No CPU limit. Design and measurements: `docs/apptainer_sandbox.md`. | `tests/sandbox/test_apptainer.py` (marked `apptainer`) |
| `evaluator.py` | Runs a program against each test category (initial, public, new-feature, existing) in its own sandbox run, reads the JUnit reports, drops superseded tests by exact id, and validates tasks (references pass, planted bugs fail as declared, the program before each change fails its tests). Independent runs go in parallel (`execution.sandbox_workers`). | `tests/sandbox/test_evaluator.py` (mostly `docker`) |

## Collection (`src/harness/collection/`)

| Unit | Description | Unit tests |
|---|---|---|
| `editor.py` | Editor turn loop: a fresh bounded prompt each turn with one-line summaries of the latest `history_turns` turns, full-file replies and `RUN_CHECKS`/`DONE`, cumulative public checks in the sandbox (`checks_passed` once every public check passes), budgets on turns, tokens and wall time. Bad replies, replies that change nothing, and `RUN_CHECKS` on already-checked code are wasted turns (the checks are not rerun), never crashes. `PROTOCOL_VERSION` (3) is part of the editor key. | `tests/collection/test_editor.py` |
| `collect.py` | Collection: writer samples → parse → initial checks → editing trials → store → preference files; resumes at every level, including mid-trial replay from the call cache; `report` rebuilds the files from the store with no model calls; `--until writer\|initial\|edit` stops after a stage. | `tests/collection/test_collect.py`, `tests/integration/test_end_to_end.py` (marked `docker`) |
| `scorer.py` | Trial scores (consecutive changes before the first failure), step and editor endings, `strict` and `weak_dominance` rules under `all_pairs` and `best_vs_worst` pairing, per-task pair caps and the program cap (`tasks.max_programs`), ablations (fewer changes or reps), exclusion counts by reason, preference pairs, report files and `summary.txt`. | `tests/collection/test_scorer.py` |

## Data, prompts and environment

| Unit | Description | Tests |
|---|---|---|
| `tests/data/tasks/record_store/` | Example task the tests run on (not a real task): spec, 3 changes, 2 sequences, 5 reference solutions, 5 planted bugs (the required 3 plus 2 extras). Its initial tests skip two spec rules (see `task.yaml`). | `tests/test_registry.py` (structure, leaks); `tests/sandbox/test_evaluator.py::test_record_store_task_is_sound` (behavior) |
| `prompts/writer_v1.md` | Writer prompt template (`$entry_files`, `$spec`, `$public_checks`). | `tests/test_registry.py` |
| `prompts/editor_v2.md` | Editor instructions template (`$request`, `$files`, `$history`, `$feedback`, `$allowed_files`, `$turns_left`). | `tests/collection/test_editor.py` |
| `prompts/editor_patch_v1.md` | The same for `editor.edit_format: search_replace`: asks for SEARCH/REPLACE edits instead of whole files. | `tests/collection/test_editor.py` |
| `docker/sandbox/Dockerfile` | Sandbox image `harness-sandbox:py3.11-v1`: Python 3.11 pinned by digest, with the pytest and Hypothesis versions from `uv.lock`. | `tests/sandbox/test_runner.py` |
| `docker/sandbox/sandbox.def` | The same image for Apptainer (same digest and packages), built into `execution.apptainer_image`. | `tests/sandbox/test_apptainer.py` (the two files must match) |
| `fixtures/mock/` | Mock writer and editor responses for the deterministic backend. | `tests/models/test_backends.py`, `tests/integration/test_writer_replay.py` |
| `configs/` | `base.yaml`, `mock.yaml` (deterministic mock writer and editor on the example task), `all_tasks.yaml` (every real task, for `validate-tasks`), `rtx5070_pc.yaml` (the main config: 7B writer and 14B editor in Ollama on the RTX 5070), `rtx5070_editor_probe.yaml` (a small first editor run), `rtx5070_train.yaml` (data collection on the 36 train tasks, frozen settings), `noahs_laptop.yaml` (the 7B model as writer and editor, for cheap early checks), and `nexus.yaml` (the Nexus cluster: the proposal's 7B writer and 14B editor in Ollama, Apptainer sandbox), then one config per later experiment (`rtx5070_hist*` for the history suite: `_train_` collections, `_dev_` and `_eval_` per writer; `nexus_*` for the cluster), each with a header saying what it is for and how to run it. `execution` holds settings that never affect results. | `tests/test_config.py` (committed configs load), `tests/test_headers.py` (headers) |

## Integration tests (`tests/integration/`)

| Test file | What it exercises | Marker |
|---|---|---|
| `test_writer_replay.py` | registry → writer prompt → `CachedBackend(MockBackend)` → parser → store; replay with zero model calls, in memory and after closing and reopening SQLite. | none |
| `test_end_to_end.py` | Full collection on record_store with the mock writer and editor in the real sandbox: expected scores, one pair (modular over tangled), duplicate excluded; a rerun makes 0 model calls and leaves the store identical; an interrupted trial resumes from the cache; `report` and `validate-tasks` commands. | `docker` |

## Shared test support

| File | Purpose |
|---|---|
| `tests/conftest.py` | `--slow` option; skips `docker` tests when no daemon answers, `apptainer` tests without the apptainer CLI, and `slow` tests unless asked. |
| `tests/helpers.py` | Builds valid config files for tests. |
| `tests/data/` | Test inputs: the example task, and a real model answer for the parser test. pytest doesn't collect them (see `conftest.py`). |
| `tests/test_headers.py` | Enforces the course rules: every Python file (package, scripts, tests, tasks, examples) has a header with a Usage section, every function and class in the package and the scripts has a docstring, and every config, Slurm and container file starts with a comment block. |
| `tests/scripts/conftest.py` | Puts `scripts/` on the import path, so each script's tests import it as a module. |

## Writer evaluation (`src/harness/evaluation/`)

| Unit | Purpose | Tests |
|---|---|---|
| `records.py`, `export.py` | Validate evaluation records and read consistent SQLite snapshots without source-store writes. Preserve initial failures, unresolved work and source provenance. | `tests/evaluation/test_export.py` |
| `analysis.py`, `report.py` | Family-weighted outcomes, paired exploratory bootstrap intervals, coverage and costs; safe JSON/CSV/Markdown output. | `tests/evaluation/test_analysis.py` |
| `plan.py`, `cli.py` | Matched plans, dry-run, explicit isolated collection, locks, snapshots and offline/completed resume. | `tests/evaluation/test_plan.py`, `test_cli.py`, optional `test_docker.py` |
| `storage.py` | Atomic non-overwriting evidence publication and safe interrupted writes. | `tests/evaluation/test_audit.py` |
| `source.py` | Non-executing descriptive source/comment/docstring measurements, with explicit unknowns. | `tests/evaluation/test_source.py` |

Instructions, proposal mapping and first-version limitations: [evaluation.md](evaluation.md).

Additional evaluation units:

| Unit | Purpose | Tests |
|---|---|---|
| `diagnostics.py` | Planned-checkpoint ledger and first-stop accounting; never invents later outcomes. | `tests/evaluation/test_diagnostics.py` |
| `integrity.py` | Read-only manifest verification and score recomputation from saved records. | `tests/evaluation/test_integrity.py` |
| `dashboard.py` | Self-contained, escaped HTML dashboard with display-only filters. | `tests/evaluation/test_dashboard.py` |

| Analysis unit | Purpose | Tests |
|---|---|---|
| `preflight.py` | Read-only readiness, local model advertisements and Docker/image inspection. | `test_preflight.py` |
| `matching.py` | Outcome-blind whole-family size matching and separate sensitivity reports. | `test_matching.py` |
| `seeds.py` | Observed checkpoint variation with task-family uncertainty. | `test_seeds.py` |
| `review.py` | Immutable cases, verified source previews and separate human annotations. | `test_review.py` |
| `figures.py` | Reproducible, labeled PNG/SVG export with optional Matplotlib. | `test_figures.py` |
| `artifacts.py` | Non-overwriting derived bundles, safe CSV text and source-report binding. | Workflow and integrity tests |
| `contract.py` | Freeze planned checkpoint/seed/task coverage before inference and verify later exports. | `test_contract.py` |
| `joint.py` | Separate paired editing comparison using the same initially correct task/seed cells. | `test_joint.py` |

`test_extension_cli.py` checks that the public saved-only commands interoperate
without contacting model or container backends.

## Analysis and data-building scripts (`scripts/`)

Each script answers one question from stored results (or builds one
training file) and has its usage in its header. Most run from `harness/`
with `uv run python scripts/NAME.py`; the history-suite analyses run from
`harness/scripts` with `PYTHONPATH=. ../.venv/bin/python NAME.py`, as their
headers say. Every script's unit tests are in `tests/scripts/test_NAME.py`
(`partial_credit` and `static_ranking`: `tests/test_NAME.py`); they run on
small synthetic inputs and never touch the store, models or Docker.

**Building training data**

| Script | What it does |
|---|---|
| `filter_pairs.py` | Filters the scorer's pairs into a DPO training file (repetition wins, cosmetic pairs). |
| `match_pairs.py` | Takes as many pairs per task from one DPO file as another file has. |
| `flip_pairs.py` | Swaps chosen and rejected in a given share of pairs (the label-noise control). |
| `static_ranking.py` | Pairs ranked by Radon's Maintainability Index (the static-ranking baseline). |
| `sft_programs.py` | Passing writer programs as SFT rows (the correctness-only baseline). |
| `chosen_programs.py` | The chosen program of each pair as SFT rows (SFT on the editor's choices). |
| `correctness_pairs.py` | A passing program over a failing one of the same task. |
| `drop_early.py` | Drops rows whose program implements a later change early (foresight). |
| `counterfactual_pairs.py` | Each history-suite train program against its rewritten version, labelled by the editor. |
| `copy_counterfactual.py` | A third, copy-on-write version of those programs, and its pairs. |
| `commit_counterfactual.py` | A fourth version with one commit point; also counts the designs of any writer's samples. |

**Comparing writers on the eval tasks**

| Script | What it does |
|---|---|
| `eval_summary.py` | Per-task editing results of one writer. |
| `eval_compare.py` | Two writers task by task, with a paired task bootstrap. |
| `hist2_seed_pool.py` | Two groups of writers pooled over training seeds (history suite). |
| `ablation_compare.py` | Where an editor-view ablation differs from the normal run. |
| `design_classes.py` | Which designs a writer's programs use and how each fared. |
| `hist2_design_within.py` | Editing scores within tasks and design classes. |
| `hist2_two_editors.py` | The same programs edited by two editors. |
| `editor_counterfactual.py` | The commit-point versions under a second editor (Phi-4). |
| `hint_summary.py`, `train_undo_by_hint.py` | How programs drawn with each design hint fared. |

**Diagnostics and probes**

| Script | What it does |
|---|---|
| `diagnostics.py` | Headroom of the eval and stability of the editing labels. |
| `noise_ceiling.py` | How well any writer could rank labels this noisy. |
| `selection.py` | Best-of-k selection by the editor, scored on the other sequence. |
| `step_effects.py` | Which single changes the program decides. |
| `edit_carryover.py` | Whether the size of successful edits carries over between sequences. |
| `winner_features.py` | What separates the editor's winners from its losers. |
| `implicit_reward.py` | Whether a trained writer prefers the editor's winners on unseen pairs (GPU). |
| `obscure_check.py` | Whether programs still pass once obscured. |
| `design_probe.py` | Hand-written variants of a program through its change sequences. |
| `foresight_gate.py` | The foresight gate: do programs written with the later changes in view edit better. |
| `partial_credit.py` | A finer editing score than changes completed. |
| `nesting_probe.py`, `undo_designs.py`, `state_container_observe.py`, `reflect_mechanism.py` | What makes a program easy to add undo to (final report §7.8). |
| `reflect_example.py` | The editor's model writes the design hint from its own failures (§7.9). |

**Serving and figures**

| Script | What it does |
|---|---|
| `merge_lora.py` | Merges a LoRA adapter into its base model, one weight file at a time. |
| `gguf_quant_types.py` | Repeats a GGUF's per-tensor quantization types for `llama-quantize`. |
| `report_figures.py`, `new_approach_figures.py`, `counterfactual_figure.py` | The report's figures. |
| `slide_all_methods.py`, `slide_all_methods_pass.py`, `slide_approach1.py`, `slide_approach1_pass.py` | Slide charts. |
| `collect_nexus.sbatch`, `train_nexus.sbatch`, `partial_credit_nexus.sbatch` | Slurm jobs for the Nexus cluster. |
