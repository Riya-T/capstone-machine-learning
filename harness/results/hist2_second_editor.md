# A second editor on the history suite

Every other result uses one editor, Qwen2.5-Coder-14B, from the same family
as the writer. This page repeats the history-suite eval with an editor from
outside that family, to see whether the trained writers' programs are
easier to change for another model too. The plan, the usability rule and
the three comparisons were fixed before each run (`docs/progress_report.md`,
"Second editor", 2026-11-29).

Everything but the editor is as in `hist2_eval.md`: the 10 eval tasks, 2
sequences of 3 changes each, 5 turns, 1 trial per sequence, up to 8 passing
programs per task in sample order, the eval tasks' files from before
c066f99. The writers' samples are the stored ones, so only the editing is
new. The writers: base, prompted with the worked example (16 samples), D
(seeds 42, 43, 44) and the second training round (seeds 42, 43, 44).

## Choosing the editor

The editor had to come from outside the Qwen family, fit the 12 GB GPU with
an 8k context, and pass a usability rule on the dev tasks: on the base
writer's dev programs, get the first change done in at least 23% of the 48
trials, half the 14B editor's 46%. An editor below that is too weak for
this testbed and gets no eval. The order was fixed beforehand:
DeepSeek-Coder-V2-Lite; after it failed, Phi-4, with Gemma 3 12B only if
Phi-4 failed too.

| Task | 14B editor | DeepSeek-Coder-V2-Lite | Phi-4 |
|---|---:|---:|---:|
| choir_sections | 50% | 31% | 44% |
| photo_albums | 50% | 6% | 25% |
| seed_vault | 38% | 0% | 31% |
| **First change works (48 trials)** | **46%** | **12%** | **33%** |
| Changes done before first failure, of 2 | 0.46 | 0.12 | 0.35 |

tram_lines has no passing base-writer programs. Runs:
20261129T113450Z-2f2b5e (DeepSeek) and 20261129T150933Z-f2f525 (Phi-4).

**DeepSeek-Coder-V2-Lite** (16B mixture of experts, `deepseek-coder-v2:16b`,
4-bit). Its first check gave 2%, because of how its replies were read, not
what they said: every reply starts with a space, and in 202 of 227 the
space comes right before the opening fence (" ```python file=vault.py").
The harness reads a fence only at the start of a line, so the code was
never applied and the commands after it counted as code (run
20261129T080757Z-fb32cf). With the space removed it got 12%: its code is
applied and checked, and 31 of 54 steps still run out of turns while a
public check fails. Too weak, so no eval.

**Phi-4** (14.7B, Microsoft, `phi4:14b`, 4-bit, 9.8 GB on the GPU). Before
its check, 12 replies to real first-turn prompts showed two habits that
would have scored it 0 whatever its code: it never writes the `file=`
label (only ```python), and it never sends RUN_CHECKS or DONE, even after
the "files were applied" reminder. Gemma 3 12B sent a command in 2 of 11
replies; the 14B editor left it out in 2 of 6 first replies and sent
RUN_CHECKS on the next turn each time.

## Reply settings

Three editor settings handle these habits. They are on for the second
editor only, off everywhere else, and left out of the settings hashes when
off, so no earlier result changed (`config.REPLY_FIXES`, tests in
`tests/collection/test_editor.py`):

- `strip_leading_whitespace`: whitespace before a reply's first character
  is removed before the reply is read.
- `label_single_block`: the editor may change one file, so a reply whose
  only code block has no label counts as that file.
- `check_every_reply`: code sent without a command is checked as if the
  reply ended with RUN_CHECKS.

They change how a reply is read, not what the editor sees or how a step is
scored, and they are the same for every writer, so the comparisons between
writers stay fair. They make the usability rule a little easier than it
was for the 14B editor, for which a reply without a command costs a turn.

On the base writer's eval programs, Phi-4 does about as well as the 14B
editor: 0.33 changes done before the first failure against 0.28, and the
first change works in 29% of the 138 trials against 28% (run
20261129T162336Z-3f72a0).

## Results

Eight evals, one per writer, with no infrastructure errors, from 08:23 on
11-29 to 10:10 on 11-30 (about 26 GPU-hours):

| Writer | Run | Editing steps |
|---|---|---:|
| Base | 20261129T162336Z-3f72a0 | 185 |
| Prompted | 20261129T233710Z-9ac55b | 106 |
| D seed 42 | 20261130T005711Z-8ce845 | 155 |
| D seed 43 | 20261130T105547Z-0d68a6 | 202 |
| D seed 44 | 20261130T145401Z-4ef0c9 | 160 |
| Second round seed 42 | 20261129T202542Z-e24155 | 160 |
| Second round seed 43 | 20261130T040518Z-f021f4 | 189 |
| Second round seed 44 | 20261130T071839Z-f8a198 | 192 |

The writers' samples are the stored ones, so which samples pass the
initial checks, and every pass rate, is as in `hist2_eval.md`. Each
editor edits the same programs.

### The comparisons fixed before the run

Each group's mean per task over its three seeds, paired task bootstrap
(`scripts/hist2_seed_pool.py`); programs that pass on the 8 tasks where
every writer has an edited program, per writer sample on all 10.

| Over three seeds (95% interval) | Phi-4 | 14B editor, same programs |
|---|---|---|
| 1. Second round − base | +0.68 (+0.40 to +1.06); 1.01 against 0.32 | +0.54 (+0.32 to +0.77); 0.82 against 0.29 |
| 2. D − base | +0.28 (+0.20 to +0.37); 0.61 against 0.32 | +0.34 (+0.17 to +0.53); 0.63 against 0.29 |
| 3. Second round − prompted | +0.01 (−0.42 to +0.42); 1.01 against 1.00 | −0.11 (−0.35 to +0.09); 0.82 against 0.93 |
| 3. Second round − prompted, per writer sample | +0.14 (−0.07 to +0.32); 0.34 against 0.21 | +0.18 (+0.02 to +0.35); 0.32 against 0.14 |
| Second round − base, per writer sample | +0.12 (−0.05 to +0.27) | +0.14 (−0.01 to +0.29) |
| D − base, per writer sample | +0.04 (−0.07 to +0.14) | +0.13 (−0.00 to +0.28) |

The last two rows were not among the fixed comparisons; they are reported
alongside.

1. **The second round's gain carries over to Phi-4.** On programs that
   pass, Phi-4 gets +0.68 changes further on its programs than on the base
   writer's, a little more than the 14B editor (+0.54).
2. **So does D's**, +0.28 against +0.34, with an interval clear of 0.
3. **Against the prompted writer, the result is the same on programs that
   pass, and weaker per sample.** On programs that pass, the second round
   is level with the prompt (+0.01), as with the 14B editor (−0.11). Per
   writer sample it is ahead by about as much (+0.14 against +0.18), but
   the interval now includes 0. With the 14B editor, that lead was clear
   against the 16-sample control and borderline against the 32-sample one,
   so it is not confirmed.

### Each writer against the base writer

Changes done before the first failure on programs that pass, paired task
bootstrap (`scripts/eval_compare.py`), on the tasks where both writers have
an edited program:

| Writer | Tasks | 14B editor | Phi-4 | Whole sequence works, Phi-4 (base → writer) |
|---|---:|---|---|---|
| Prompted | 10 | +0.56 (+0.37 to +0.75) | +0.68 (+0.38 to +0.97) | 2% → 11% |
| D seed 42 | 9 | +0.24 (+0.10 to +0.39) | +0.19 (+0.05 to +0.34) | 2% → 4% |
| D seed 43 | 10 | +0.53 (+0.26 to +0.83) | +0.41 (+0.24 to +0.60) | 2% → 9% |
| D seed 44 | 8 | +0.45 (+0.23 to +0.69) | +0.39 (+0.24 to +0.56) | 0% → 7% |
| Second round seed 42 | 8 | +0.56 (+0.34 to +0.77) | +0.45 (+0.26 to +0.67) | 0% → 10% |
| Second round seed 43 | 9 | +0.57 (+0.25 to +0.93) | +0.89 (+0.54 to +1.29) | 2% → 21% |
| Second round seed 44 | 9 | +0.64 (+0.34 to +0.99) | +0.79 (+0.42 to +1.26) | 2% → 19% |

Every writer's interval excludes 0 with both editors. With Phi-4 the first
change works on 29% to 32% of the base writer's trials, 46% to 53% of D's
and 49% to 73% of the second round's.

### The same programs with both editors (computed after the results)

- **Within designs** (`scripts/hist2_design_within.py --suffix _phi4`):
  - Every trained writer's in-place programs score above the base writer's
    in-place programs, with every interval above 0:
    - D: +0.40, +0.39 and +0.57.
    - Second round: +0.54, +0.94 and +1.03.
    - The 14B editor gave +0.47 to +0.71.
  - Their copy programs score below the prompted writer's for the same
    three writers as with the 14B editor (D seeds 42 and 44, second round
    seed 42; −0.43 to −0.61). For the other three the intervals include 0.
  - Their in-place programs are level with the prompted writer's copy
    programs (−0.28 to +0.44). Only second-round seed 44 is ahead, and its
    interval starts at 0 (+0.44, +0.00 to +0.87).
- **Phi-4 is better than the 14B editor on copy programs** (0.78 against
  0.60, mean per task over all writers' copy programs). On in-place
  programs it is about the same (0.73 against 0.69). That is why the
  prompted writer, all of whose passing programs are copies, scores higher
  with Phi-4 (1.01 against 0.84).
- **The two editors agree on which programs are easy**
  (`scripts/hist2_two_editors.py --suffix _phi4`). Over the 418 programs
  both edited, a program's mean score under each editor, with its task's
  mean taken out, correlates at 0.45 (0.30 to 0.58, bootstrap over the 10
  tasks). Within a design class the correlation is 0.45 among in-place
  programs and 0.42 among copy programs, so the agreement is more than copy
  against in-place. Each program has only 2 trials per editor, and that
  noise lowers the correlation. A writer's gain over the base writer on a
  task correlates at 0.43 between the editors (63 writer-task cells).

### What this says

The history-suite gain is not tied to the editor from the writer's own
family. Phi-4 is another company's model and was not used for any
training, pair or choice. It gets further on every trained writer's
programs than on the base writer's, by about as much as the 14B editor.
The in-place programs carry the gain with both editors, and the two
editors largely agree on which programs are easy to change. What does not
change is the comparison with the prompt. Training does not beat the
worked example on programs that pass, and the per-sample lead over it is
not confirmed with Phi-4.

Limits:
- Phi-4 is one more editor, run 4-bit, on the same 8 to 10 eval tasks
  with one trial per sequence.
- Phi-4 needed three settings for how its replies are read.

## Reproduce

From `harness/`, inside WSL, with the eval tasks' files from before
c066f99 (`git checkout c066f99^ -- harness/tasks/{coin_vaults,grain_silos,rehearsal_setlists,server_racks}`,
then `git checkout HEAD -- ...` afterwards):

```bash
# Ollama model with an 8k context
printf "FROM phi4:14b\nPARAMETER num_ctx 8192\n" > phi4.modelfile
ollama create phi4-14b-ctx8k -f phi4.modelfile
# usability check (dev tasks; needs HEAD's files), then one eval per writer
.venv/bin/python -m harness collect --config configs/rtx5070_hist2_dev_phi4.yaml
for x in "" _hinted _hist2_rpo_d _hist2_rpo_d_s43 _hist2_rpo_d_s44 _hist2_r2a _hist2_r2a_s43 _hist2_r2a_s44; do
  .venv/bin/python -m harness collect --config configs/rtx5070_hist2_eval${x}_phi4.yaml
done
cd scripts
PYTHONPATH=. ../.venv/bin/python eval_summary.py --config ../configs/rtx5070_hist2_dev_phi4.yaml
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group base=_phi4 \
  --group r2=_hist2_r2a_phi4,_hist2_r2a_s43_phi4,_hist2_r2a_s44_phi4
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group base=_phi4 \
  --group d=_hist2_rpo_d_phi4,_hist2_rpo_d_s43_phi4,_hist2_rpo_d_s44_phi4
PYTHONPATH=. ../.venv/bin/python hist2_seed_pool.py --group prompted=_hinted_phi4 \
  --group r2=_hist2_r2a_phi4,_hist2_r2a_s43_phi4,_hist2_r2a_s44_phi4
PYTHONPATH=. ../.venv/bin/python eval_compare.py --base ../configs/rtx5070_hist2_eval_phi4.yaml \
  --other ../configs/rtx5070_hist2_eval_hist2_r2a_phi4.yaml   # and each other writer
PYTHONPATH=. ../.venv/bin/python hist2_design_within.py --suffix _phi4
PYTHONPATH=. ../.venv/bin/python hist2_two_editors.py --suffix _phi4
```

The DeepSeek configs are `configs/rtx5070_hist2_*_dsc.yaml`; the Gemma 3
configs (`_gemma.yaml`) were not run, because Phi-4 passed its check.
