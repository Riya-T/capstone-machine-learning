"""Editor turn loop: lets the editor model make one change to a program.

Each turn the editor gets a fresh prompt with the change request, the
current files, the full result of its last turn, and a one-line summary of
each of its latest few turns (editor.history_turns). The prompt never grows
without bound, and it never contains private tests or later changes.

The editor replies with complete new files (editor.edit_format: whole_file),
SEARCH/REPLACE edits of the current files (search_replace; see
models/patch.py) or complete functions and methods spliced in by name
(functions: the program is shown as an outline with function bodies hidden
until a SHOW line opens them; see models/outline.py), and/or one command:
- RUN_CHECKS: apply the files and run the public checks; results come next turn.
- DONE: apply the files and finish.
The step also finishes as soon as every public check passes.

A turn is wasted (nothing new applied or run, and the editor is told why)
when the reply is cut off, breaks the format, writes a file it may not
touch, has edits none of which match the current file, has no files and no
command, or changes nothing. Edits that match are applied even when others
in the same reply don't; the editor is told which were skipped, and a DONE
in that reply counts as RUN_CHECKS. RUN_CHECKS on code
that was already checked doesn't rerun the checks; the earlier result is
shown instead. Together with a new seed each turn, this stops the editor
from repeating the same reply until it runs out of turns, which happened
in the pilot.

A step ends as "done", "budget_exhausted" (turns, tokens, time, or a
program too big for the prompt) or "infra_error" (the model or the sandbox
failed; never scored).

Usage:
    editor = Editor(cfg.editor, evaluator)
    backend = CachedBackend(make_backend(cfg.editor.backend, rep_seed), store)  # one per trial
    shown = editor.view(program)  # before a sequence's first step (editor.view_transform)
    outcome = editor.edit(backend, shown, task.sequence("s1").steps[0])
    outcome.status, outcome.program, outcome.tokens_in, outcome.diff_lines
"""

from __future__ import annotations

import difflib
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from ..config import EditorConfig
from ..models.backends import Backend, BackendError
from ..models.outline import (
    FunctionEditError,
    apply_blocks,
    outline_program,
    resolve_names,
    show_requests,
    without_show_lines,
)
from ..models.parser import (
    code_blocks,
    label_single_block,
    parse_program,
    prose_lines,
    render_program,
)
from ..models.patch import EditError, apply_edits, split_edits
from ..registry import Program, Step, load_template
from ..sandbox.evaluator import CategoryResult, Evaluator
from .view import make_view

EditStatus = Literal["done", "budget_exhausted", "infra_error"]
# Part of the editor result key: raise it whenever a code change alters how
# the editor behaves or what it sees, so stored trials from the old behavior
# are not reused. 1: original loop. 2: finishes when every public check
# passes; check output keeps full failure lines and short tracebacks.
# 3: per-turn seeds, turn summaries ($history), unchanged replies caught.
PROTOCOL_VERSION = 3
TEMPLATE_FIELDS = frozenset(
    {"request", "files", "feedback", "history", "allowed_files", "turns_left"}
)
RUN_CHECKS, DONE = "RUN_CHECKS", "DONE"

FIRST_FEEDBACK = "Nothing yet: this is your first turn."
APPLIED = "Your files were applied. Send RUN_CHECKS to test them, or DONE to finish."
REMINDER = (
    "Reply with complete files as ```python file=<path> blocks and/or RUN_CHECKS or "
    "DONE on a line by itself, outside any code block."
)
CUT_OFF = (
    "Your last reply was cut off at the length limit, so nothing from it was applied. "
    "Send shorter replies: only the files you change. " + REMINDER
)
UNCHANGED = (
    "Your files were identical to the current ones, so nothing changed. "
    "Change the code, or send DONE if the change is complete."
)
NOT_RERUN = (
    "The program has not changed since the last check, so the checks were not run "
    "again; they would fail the same way. Change the code before sending RUN_CHECKS. "
    "The last check result was:\n\n"
)
NO_HISTORY = "None yet: this is your first turn."
HISTORY_LINE_CHARS = 300  # each turn summary is cut to this length

MAX_LISTED = 3  # skipped edits listed in the feedback
PATCH_REMINDER = (
    "Reply with SEARCH/REPLACE edits (the file name, a line <<<<<<< SEARCH, the exact "
    "current lines, a line =======, the new lines, a line >>>>>>> REPLACE) and/or "
    "RUN_CHECKS or DONE on a line by itself, outside any edit."
)
FUNCTIONS_REMINDER = (
    "Reply with complete definitions of only the functions, methods and classes you change "
    "or add, in ```python file=<path> blocks (a method inside its class), and/or SHOW "
    "<names>, RUN_CHECKS or DONE on a line by itself, outside any code block."
)


@dataclass(frozen=True)
class _Text:
    """Feedback wording that depends on editor.edit_format. Whole-file
    wording must not change: replayed trials need byte-identical prompts."""

    unit: str  # what a reply sends: "files" or "edits"
    reminder: str
    cut_off: str
    applied: str
    unchanged: str


WHOLE_FILE_TEXT = _Text("files", REMINDER, CUT_OFF, APPLIED, UNCHANGED)
SEARCH_REPLACE_TEXT = _Text(
    unit="edits",
    reminder=PATCH_REMINDER,
    cut_off=(
        "Your last reply was cut off at the length limit, so nothing from it was applied. "
        "Send shorter replies: only the edits you need. " + PATCH_REMINDER
    ),
    applied="Your edits were applied. Send RUN_CHECKS to test them, or DONE to finish.",
    unchanged=(
        "Your edits left the files as they were, so nothing changed. "
        "Change the code, or send DONE if the change is complete."
    ),
)
FUNCTIONS_TEXT = _Text(
    unit="code",
    reminder=FUNCTIONS_REMINDER,
    cut_off=(
        "Your last reply was cut off at the length limit, so nothing from it was applied. "
        "Send shorter replies: only the functions you change. " + FUNCTIONS_REMINDER
    ),
    applied="Your code was applied. Send RUN_CHECKS to test it, or DONE to finish.",
    unchanged=(
        "Your code left the program as it was, so nothing changed. "
        "Change the code, or send DONE if the change is complete."
    ),
)


class _Unusable(Exception):
    """A reply from which nothing can be applied (raised), or the edits a
    reply had skipped (returned): what to tell the editor, and the text for
    the turn summaries."""

    def __init__(self, feedback: str, note: str) -> None:
        """Store the feedback for the editor and the note for the turn summary."""
        self.feedback = feedback
        self.note = note


@dataclass(frozen=True)
class EditOutcome:
    """Return one editing step's final program, status, and resource usage."""

    status: EditStatus
    program: Program  # the files after the step (everything applied so far)
    # done, checks_passed, max_turns, max_total_tokens, wall_time,
    # prompt_too_large, or an error message
    reason: str
    turns: int  # replies received
    wasted_turns: int  # replies that applied nothing and ran nothing
    model_calls: int  # generate() calls (cached replays included)
    tokens_in: int
    tokens_out: int
    wall_s: float
    diff_lines: int  # lines added plus lines removed, over all files
    infra_cause: str = ""  # backend_error, or the sandbox's cause code


class Editor:
    """Run bounded, feedback-driven editing sessions for individual changes."""

    def __init__(
        self,
        cfg: EditorConfig,
        evaluator: Evaluator,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Store the config and evaluator, and load the view, prompt template and
        edit-format instructions that every session uses."""
        self.cfg = cfg
        # What the editor sees of a program at the start of a sequence.
        self.view = make_view(cfg.view_transform)
        self.evaluator = evaluator
        self.template = load_template(cfg.prompt_template, TEMPLATE_FIELDS)
        self.functions = cfg.edit_format == "functions"
        self.text = {"search_replace": SEARCH_REPLACE_TEXT, "functions": FUNCTIONS_TEXT}.get(
            cfg.edit_format, WHOLE_FILE_TEXT
        )
        self._clock = clock  # injectable so wall-time tests don't sleep

    def edit(self, backend: Backend, program: Program, step: Step) -> EditOutcome:
        """Run the turn loop for one change; never raises for anything the
        model does."""
        budget = self.cfg.budget
        start = self._clock()
        allowed = sorted(program)  # the editor may only rewrite these files
        files = dict(program)
        feedback = FIRST_FEEDBACK
        history: list[str] = []  # one summary line per turn
        checked: tuple[Program, str] | None = None  # files at the last check run, its feedback
        opened: set[str] = set()  # functions shown in full (edit_format functions)
        turns = wasted = calls = tokens_in = tokens_out = 0

        def note(text: str) -> None:
            """Keep a bounded one-line summary of the latest editor reply."""
            history.append(_cut(f"Turn {turns}: {text}", HISTORY_LINE_CHARS))

        def finish(status: EditStatus, reason: str, cause: str = "") -> EditOutcome:
            """Build the terminal outcome using the current edits and counters."""
            return EditOutcome(
                status=status,
                program=dict(files),
                reason=reason,
                turns=turns,
                wasted_turns=wasted,
                model_calls=calls,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                wall_s=self._clock() - start,
                diff_lines=diff_lines(program, files),
                infra_cause=cause,
            )

        while True:
            # Budgets are checked before each call; a reply already received
            # is always processed.
            if turns >= budget.max_turns:
                return finish("budget_exhausted", "max_turns")
            if tokens_in + tokens_out >= budget.max_total_tokens:
                return finish("budget_exhausted", "max_total_tokens")
            if self._clock() - start >= budget.wall_time_s:
                return finish("budget_exhausted", "wall_time")

            prompt = self.build_prompt(
                step, files, feedback, history, allowed, budget.max_turns - turns, opened
            )
            if len(prompt) > self.cfg.max_prompt_chars:
                return finish("budget_exhausted", "prompt_too_large")
            try:
                reply = backend.generate(prompt)
            except BackendError as exc:
                return finish("infra_error", str(exc), cause="backend_error")
            if self.cfg.strip_leading_whitespace:
                reply = reply.lstrip()
            if self.cfg.label_single_block and len(allowed) == 1 and not self.functions:
                reply = label_single_block(reply, allowed[0])
            turns += 1
            calls += 1
            usage = backend.last_usage
            finish_reason = usage.finish_reason if usage else None
            tokens_in += _tokens(usage.prompt_tokens if usage else None, prompt)
            tokens_out += _tokens(usage.completion_tokens if usage else None, reply)

            if finish_reason == "length":
                wasted += 1
                feedback = self.text.cut_off  # never apply a half-written reply
                note("reply cut off at the length limit; nothing applied")
                continue
            shown, newly = "", []  # what SHOW lines opened (functions only)
            seen = set(opened)  # code may replace only what was open before this reply
            if self.functions:
                found, unknown = resolve_names(files, show_requests(reply.split("\n")))
                newly = [n for n in found if n not in opened]
                opened.update(found)
                shown = show_feedback(newly, found, unknown)
            try:
                changed, commands, skipped, names = self.read_reply(
                    reply, files, allowed, finish_reason, seen
                )
            except _Unusable as exc:
                if newly:  # the SHOW still counts
                    feedback = f"{exc.feedback}\n\n{shown}"
                    note(f"{exc.note}; opened {', '.join(newly)}")
                    continue
                wasted += 1
                feedback = f"{exc.feedback}\n\n{shown}" if shown else exc.feedback
                note(exc.note)
                continue
            if not changed and not commands:
                if newly:
                    feedback = shown
                    note(f"opened {', '.join(newly)}")
                    continue
                wasted += 1
                unit = self.text.unit
                if shown:
                    feedback = f"{shown} {self.text.reminder}"
                    note("SHOW opened nothing new; nothing applied")
                else:
                    feedback = f"Your reply had no {unit} and no command. {self.text.reminder}"
                    note(f"reply had no {unit} and no command; nothing applied")
                continue
            if self.cfg.check_every_reply and not commands:
                commands = {RUN_CHECKS}

            before = dict(files)
            files.update(changed)
            opened.update(names)
            sent = describe_files(before, files, changed)
            if names:
                sent = f"sent {', '.join(names)} in {sent.removeprefix('sent ')}"
            if newly:
                sent += f"; opened {', '.join(newly)}"
            warning = f"{shown}\n\n" if shown else ""  # SHOW results (functions only)
            if skipped is not None:  # edits or code that were skipped
                warning += skipped.feedback + "\n\n"
                sent += f" ({skipped.note})"
                if DONE in commands:
                    # The editor didn't know some edits failed: check instead of
                    # finishing, so it sees them (passing checks still finish).
                    commands = {RUN_CHECKS}
            if DONE in commands:
                return finish("done", "done")
            if RUN_CHECKS in commands:
                if checked is not None and files == checked[0]:
                    wasted += 1
                    feedback = warning + NOT_RERUN + checked[1]
                    note(f"{sent}, then RUN_CHECKS on unchanged code; checks not run again")
                    continue
                result = self.evaluator.run_category(files, step.tests.public, "public")
                if result.status == "infra_error":
                    return finish("infra_error", result.detail, cause=result.infra_cause)
                if result.status == "passed":
                    # Every public check passed: end the step as if the editor
                    # had sent DONE. The pilot showed a 7B editor rarely sends
                    # DONE and keeps re-checking a finished program until its
                    # turns run out. The hidden tests still decide the score.
                    return finish("done", "checks_passed")
                checked = (dict(files), self.check_feedback(result))
                feedback = warning + checked[1]
                note(f"{sent}, then RUN_CHECKS; {check_summary(result)}")
            elif files == before:
                wasted += 1
                feedback = warning + self.text.unchanged
                note(f"{sent}; nothing changed")
            else:
                feedback = warning + self.text.applied
                note(f"{sent}; applied, no checks run")

    def read_reply(
        self,
        reply: str,
        files: Program,
        allowed: list[str],
        finish_reason: str | None,
        opened: set[str] | None = None,
    ) -> tuple[Program, set[str], _Unusable | None, list[str]]:
        """The files a reply changes (their complete new contents), the
        commands it gives, for edits or functions the ones that were skipped,
        and for functions the qualified names it changed or added (an
        existing function counts only once `opened`); raises _Unusable when
        nothing from it can be applied."""
        skipped = None
        names: list[str] = []
        if self.functions:
            try:
                blocks = [(i, without_show_lines(c)) for i, c in code_blocks(reply)]
                blocks = [(i, c) for i, c in blocks if c]
                new, names, dropped = apply_blocks(dict(files), blocks, allowed, opened)
            except (ValueError, FunctionEditError) as exc:
                raise _Unusable(
                    f"Nothing was applied: {exc}. {FUNCTIONS_REMINDER}",
                    f"code could not be applied ({_cut(str(exc), 80)}); nothing applied",
                ) from None
            if dropped:
                listed = "\n".join(f"- {d}." for d in dropped[:MAX_LISTED])
                if len(dropped) > MAX_LISTED:
                    listed += f"\n- and {len(dropped) - MAX_LISTED} more."
                skipped = _Unusable(
                    f"Part of your code was not applied:\n{listed}\nThe rest was applied; the "
                    "program above includes it. Open a function with SHOW before changing it, "
                    "and send its complete body.",
                    f"{len(dropped)} skipped",
                )
            changed = {path: data for path, data in new.items() if data != files.get(path)}
            if blocks and not changed:
                changed = {allowed[0]: files[allowed[0]]}  # sent code, changed nothing
            prose = prose_lines(reply)
        elif self.cfg.edit_format == "search_replace":
            try:
                edits, outside = split_edits(reply, allowed)
            except EditError as exc:
                raise _Unusable(
                    f"Nothing was applied: {exc}. {PATCH_REMINDER}",
                    f"edits could not be applied ({exc.reason}); nothing applied",
                ) from None
            result = apply_edits(dict(files), edits)
            if result.failures:
                failed = len(result.failures)
                listed = "\n".join(f"- {error}." for _, error in result.failures[:MAX_LISTED])
                if failed > MAX_LISTED:
                    listed += f"\n- and {failed - MAX_LISTED} more."
                reasons = ", ".join(sorted({error.reason for _, error in result.failures}))
                if not result.applied:
                    raise _Unusable(
                        f"Nothing was applied: {failed} of {len(edits)} edits did not match "
                        f"the current file.\n{listed}\n{PATCH_REMINDER}",
                        f"no edit applied ({failed} did not match: {reasons}); nothing applied",
                    )
                skipped = _Unusable(
                    f"{failed} of {len(edits)} edits were not applied:\n{listed}\n"
                    "The other edits were applied; the current program above includes them.",
                    f"{failed} of {len(edits)} edits did not match: {reasons}",
                )
            changed = {path: result.files[path] for path in dict.fromkeys(e.path for e in edits)}
            prose = prose_lines("\n".join(outside))
        else:
            parsed = parse_program(reply, allowed, finish_reason, require_all=False)
            if not parsed.ok:
                raise _Unusable(
                    f"Nothing was applied: {parsed.failure.detail}. {REMINDER}",
                    f"reply broke the format ({parsed.failure.reason}); nothing applied",
                )
            changed, prose = parsed.files, prose_lines(reply)
        return changed, {line for line in prose if line in (RUN_CHECKS, DONE)}, skipped, names

    def build_prompt(
        self,
        step: Step,
        files: Program,
        feedback: str,
        history: list[str],
        allowed: list[str],
        turns_left: int,
        opened: set[str] | None = None,
    ) -> str:
        """The whole prompt for one turn. Its inputs are the current change's
        request, the current files (an outline for edit_format functions,
        with the `opened` functions in full), the last feedback and the turn
        summaries; nothing about private tests or later changes is passed
        in."""
        n = self.cfg.history_turns
        recent = history[-n:] if n else []
        return self.template.substitute(
            request=step.change.request.strip(),
            files=(
                outline_program(dict(files), opened or set())
                if self.functions
                else render_program(dict(files))
            ).strip(),
            feedback=feedback,
            history="\n".join(f"- {line}" for line in recent) if recent else NO_HISTORY,
            allowed_files=", ".join(allowed),
            turns_left=turns_left,
        )

    def check_feedback(self, result: CategoryResult) -> str:
        """Public check results for the next prompt, cut to the configured
        size (the middle goes first; the start and the summary at the end of
        pytest's output are the most useful parts)."""
        if result.total:
            head = f"Public checks: {result.passed} of {result.total} passed."
        else:
            head = "Public checks: no test ran (the program may fail to import)."
        if result.run_status in ("timeout", "oom"):
            head += f" The run was stopped by {result.run_status}."
        failing = [f"- {c.node_id}: {c.outcome}" for c in result.cases if c.outcome != "passed"]
        output = normalize_output(result.output.strip())
        text = "\n".join([head, *failing, "", "pytest output:", output])
        return _truncate_middle(text, self.cfg.max_check_output_chars)


def show_feedback(newly: list[str], found: list[str], unknown: list[str]) -> str:
    """What a reply's SHOW lines did, for the next prompt ("" without any)."""
    parts = []
    if newly:
        parts.append(f"Opened {', '.join(newly)}: the program above shows the full code.")
    elif found:
        parts.append(f"{', '.join(found)}: already shown in full.")
    if unknown:
        parts.append(
            f"No function or method is named {', '.join(unknown)}; the outline above lists them."
        )
    return " ".join(parts)


def check_summary(result: CategoryResult) -> str:
    """One line for the turn summaries: the pass count and the first few
    failing checks."""
    if not result.total:
        return "no public check ran (the program may fail to import)"
    text = f"public checks {result.passed} of {result.total} passed"
    failing = [c.node_id.rsplit("::", 1)[-1] for c in result.cases if c.outcome != "passed"]
    if failing:
        more = f" (+{len(failing) - 3} more)" if len(failing) > 3 else ""
        text += "; failing: " + ", ".join(failing[:3]) + more
    return text


def describe_files(before: Program, after: Program, sent: Program) -> str:
    """What a reply sent, for the turn summaries: each file with the lines it
    changed, or that no file was sent."""
    if not sent:
        return "sent no files"
    parts = []
    for path in sorted(sent):
        lines = diff_lines({path: before.get(path, b"")}, {path: after[path]})
        parts.append(f"{path} ({lines} lines changed)" if lines else f"{path} (unchanged)")
    return "sent " + ", ".join(parts)


_DURATION = re.compile(r"\bin \d+(?:\.\d+)?s(?: \(\d+:\d\d:\d\d\))?")
_ADDRESS = re.compile(r"\b0x[0-9a-fA-F]{4,}\b")


def normalize_output(text: str) -> str:
    """Remove what varies between identical runs: pytest's durations ("in
    0.31s") and memory addresses ("at 0x7f3a..."). The next prompt includes
    this text, and a replayed trial only hits the call cache if its prompts
    are byte-identical to the recorded ones."""
    return _ADDRESS.sub("0x...", _DURATION.sub("in <time>", text))


def diff_lines(before: Program, after: Program) -> int:
    """Lines added plus lines removed across all files."""
    count = 0
    for path in sorted(set(before) | set(after)):
        old = before.get(path, b"").decode("utf-8", "replace").splitlines()
        new = after.get(path, b"").decode("utf-8", "replace").splitlines()
        for line in difflib.unified_diff(old, new, lineterm="", n=0):
            if line[:1] in "+-" and not line.startswith(("+++", "---")):
                count += 1
    return count


def _tokens(reported: int | None, text: str) -> int:
    """Token count from the backend, or about 4 characters per token when the
    backend doesn't report usage."""
    return reported if reported is not None else len(text) // 4


def _cut(text: str, limit: int) -> str:
    """`text` shortened to at most `limit` characters, ending in "..." if cut."""
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _truncate_middle(text: str, limit: int) -> str:
    """`text` cut to about `limit` characters by dropping its middle, so both
    the start and the end of the check output (the failure summary) survive."""
    if len(text) <= limit:
        return text
    marker = "\n[... output truncated ...]\n"
    keep = max(0, limit - len(marker))
    return text[: keep // 2] + marker + text[len(text) - (keep - keep // 2) :]
