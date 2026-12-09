# History suite winner-only SFT

One winner-only SFT adapter was trained on December 8, 2026. In the
two-family diagnostic, the fixed editor completed more consecutive changes
on the winner-only writer's selected passing programs. The increase came
from bike docks, where fewer generated programs passed the initial tests.
The previous correctness-only control and the DPO+NLL results are described
in [the history-suite evaluation](hist2_eval.md).

| Training fact | Observed value |
| --- | --- |
| Source | `data/history-v1/hist2_dpo.jsonl`, the 83 setting D pairs |
| Training examples | 83 pair-weighted rows, 29 distinct winners, ten training families |
| Held-out families | Ten planned, disjoint from the ten source families |
| Official Qwen2.5-Coder-7B-Instruct revision | `c03e6d358207e414f1eca0bb1891e29f1db0e242` |
| Training recipe | Completion-only SFT, QLoRA r16, seed 42, three epochs, learning rate 3e-5 |
| Actual workload | 249 example presentations, 32 optimizer steps |
| Peak CUDA tensor allocation | 7.50 GiB on an RTX 5090 |
| Training-loop time | 280 seconds, excluding model load and adapter serialization |
| First and last optimizer-batch losses | 0.13809 and 0.05491 |
| Saved adapter SHA-256 | `e4086efd978da2b649cd1944685e2bb69b31c1e82fcc3ede29287de29ecc36d7` |
| Training log SHA-256 | `99b1820ae9eab638ebe0ab34be817dad1deece55309484308a99926088de0006` |

Training ran with Python 3.11.18 in WSL using PyTorch 2.8.0 with CUDA 12.8,
bitsandbytes 0.48.2, Transformers 4.57.6 and PEFT 0.18.1. The exported rows
match the source prompts and chosen completions exactly and all fit in
3,200 tokens. The longest example was 2,847 tokens. Ten export and trainer
tests passed. The [user guide](../../README.md#user-guide-running-an-experiment-end-to-end)
documents the equivalent chosen-program export, training, and serving workflow.

The tracked pair file has SHA-256
`70c655b4ff420cf148f92f836e53320eb259f2b3d48702dd1615ea8a9d41727a`
with LF line endings. The independent experiment's export contained only
`prompt` and `completion` and had SHA-256
`de9e586c78abb8a7be905f2dcda496c65a85fa366b7bd4d622b818345dc03849`.
The repository exporter adds provenance columns and preserves all 83 prompts,
completions, and their order. The diagnostic used gradient accumulation of
8, a maximum length of 3,200, LoRA alpha 32, dropout 0.05, no warmup,
maximum gradient norm 1, and an explicit PyTorch seed before training.
The full-roster chosen-SFT configs are separate from this matched two-family run.

The losses describe the training batches. They do not measure initial
correctness or how far the editor gets on held-out tasks.

## Two-family diagnostic

We selected the first two held-out families alphabetically before running
the models. Both arms used the same coding harness, task versions, Docker
image, fixed 14B editor and 8,192-token context in Ollama 0.40.21. Both
writers shared a prompt template, system message and sampling settings.
All 339 served tensor quantization types agreed. The 143 tensors outside
the adapter targets were byte-identical.

| Task and writer | Initial pass | Passing over cap | Edit trials | Mean consecutive changes | First change passes | All three changes pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bike docks, base | 9/16 | 1 | 16 | 0.000 | 0/16 | 0/16 |
| Bike docks, winner-only SFT | 3/16 | 0 | 6 | 0.667 | 3/6 | 0/6 |
| Canal locks, base | 12/16 | 4 | 16 | 0.188 | 3/16 | 0/16 |
| Canal locks, winner-only SFT | 11/16 | 3 | 16 | 0.125 | 2/16 | 0/16 |

Both initial arms generated all 32 answers and ran the initial private
tests without infrastructure errors. Eight winner-only bike-dock programs
failed the duplicate-docking check, and eight failed checks for the behavior
of closed stations. Four programs appear in both counts. These are failures
on the original requirements, before the editor receives any change.

The original writer passed 21/32 initial checks and the winner-only writer
passed 14/32. Averaging the two task means equally, the editor completed
0.094 changes per trajectory from the base shortlist and 0.396 from the
winner-only shortlist. Bike docks rose by 0.667 and canal locks fell by
0.063. The scoring population is up to the first eight distinct passing
programs per writer and task, with two edit sequences for each. Programs
over the cap have unknown edit outcomes. The shortlist gain and the
initial correctness drop describe different parts of the pipeline.

All 54 scheduled trajectories completed with 63 evaluated checkpoints and
zero infrastructure errors. The base arm used 129 editor calls in 18m24s
and the winner-only arm used 67 editor calls in 9m33s. The arms had
different numbers of passing programs to edit. Both completed within their
40-minute arm caps. Initial stages used 32 writer calls each. Zero programs
completed all three changes in a sequence.

The team's broad design classifier (`scripts/design_classes.py`) flagged
copy calls in 12 of 32 distinct winner-only programs, including six of the
14 passing programs, and zero of the 32 distinct base programs. The
copy-and-publish classifier in `scripts/commit_counterfactual.py` detected
zero copy-on-write or commit-point designs in either arm. These are
post-hoc static checks for particular code patterns. For example, the
passing bike-dock program from SFT sample index 7 uses
`copy.deepcopy(self._state["stations"][name])` to obtain one station's
bike list, then mutates the destination list and bike index in place.
Another passing program returns a copied list from its channel getter.

The editor passed undo at three reached checkpoints across two bike-dock
programs from the winner-only writer. The base arm passed zero of its
19 reached undo checkpoints across both tasks. For the bike-dock program
above, the editor added history snapshots and restored `_state`. Its
undo submissions passed 19/19 new tests, with 33/33 or 45/45 preserved
tests depending on the sequence. The other successful program had no
copy call detected by the broad classifier. The editor saved and restored
its two state attributes. These traces show the successful edits'
implementation choices. They do not identify the cause of the difference
between writers.

This single-seed, two-family diagnostic shows a shortlist gain on bike
docks alongside a lower initial pass rate. To estimate the effect of
adding DPO and test whether the benefit extends beyond bike docks, compare
winner-only SFT with fresh DPO+NLL, base and correctness-only arms across
the full held-out roster under matching conditions.

The four collector runs were `20261208T191351Z-262ab7`,
`20261208T191640Z-a10f9c`, `20261208T191849Z-626ecd` and
`20261208T193714Z-8c32b2`, using Docker image
`sha256:60b49f09c8ae67c8bad54fbf5f243a3aefac62533677277c5a276ab37a1dc9b7`.
An independent read of the saved SQLite rows reproduced the repository
summary, including each trajectory's prefix and missing/infra status.
The raw run store and trained adapter are archived locally. The completed
SQLite snapshot has SHA-256
`f2b35afbe604e233be203e241bd002e85f0215656a12aa179dec35db49de4fa3`.
