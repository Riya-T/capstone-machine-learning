# One program, four designs (final report §7.10)

The original writer's passing train programs (plain prompt), each rewritten
by code into versions that behave the same, and the 14B editor's trials on
every version, with the same seed for every version of a sequence. Train
tasks only.

| Version | Built by | What changes |
|---|---|---|
| `original` | | the writer's program |
| `rewritten` | `scripts/counterfactual_pairs.py` | Inline Method, then Encapsulate Field (an underscore on every state attribute) |
| `copy` | `scripts/copy_counterfactual.py` | all state in `self._state`; each public changing method works on `new = copy.deepcopy(self._state)` and stores `self._state = new` last |
| `commit` | `scripts/commit_counterfactual.py` | each store of the copy version goes through `def _commit(self, new): self._state = new` |
| `setter` | `scripts/commit_counterfactual.py prepare --setter` | the name control: the commit version with the method named `_set_state` |

Files:

- `<task>/<candidate[:12]>/<version>/<file>.py`: every version's code.
- `manifest.json`, `copy_manifest.json`, `commit_manifest.json`,
  `setter_manifest.json`: the programs each stage kept, and why others
  were left out.
- `trials.jsonl` (original and rewritten), `copy_trials.jsonl`,
  `commit_trials.jsonl`, `setter_trials.jsonl`: one row per program, version and sequence, with
  each change's status, its hidden tests and the score (changes done before
  the first failure).
- `phi4_trials.jsonl`: the same rows with Phi-4 as the editor
  (`scripts/editor_counterfactual.py`), for the original, copy and commit
  versions of 52 of the 80 programs, all three versions on both sequences
  (the run stopped at the report deadline).

Reports, from `harness/scripts` (`PYTHONPATH=. ../.venv/bin/python`):

- `commit_counterfactual.py report`: the four versions, L3 (commit − copy)
  and L4 (commit − original), the name control N1 (setter − commit) and
  N2 (setter − copy), and where the editor saves the state in its
  answers (the save table reads the label store, which is not in git).
- `copy_counterfactual.py report`, `counterfactual_pairs.py report`: the
  earlier stages.
- `editor_counterfactual.py report`: Phi-4's three versions, Q1 (commit −
  copy), Q2 (copy − original) and Q3 (commit − original), the 14B on the
  same programs, and Phi-4's save table.
- `counterfactual_figure.py`: `results/figures/counterfactual_versions.png`.

On the 80 programs with all four versions, undo works when reached in 2 of
142 original trials, 5 of 141 rewritten, 25 of 155 copy and 121 of 156
commit trials; with the method named `_set_state`, in 110 of 153
(setter − commit −0.07, −0.18 to +0.03). The pairs are in `data/history-v1/` (`hist2_cf*`,
`hist2_cow*`, `hist2_commit*`).
