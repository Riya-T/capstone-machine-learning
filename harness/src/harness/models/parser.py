"""Parser: turns a model's text answer into program files.

The writer prompt asks for one fenced block per file:

    ```python file=records.py
    <file contents>
    ```

Text outside the blocks is ignored. The blocks themselves are checked
strictly: each must be labelled with an allowed path, no file twice, every
file present. Anything else is a failure with a reason, never a guess,
because a guessed program is not what the model wrote. Failures are either
"truncated" (the model hit max_tokens) or "malformed" (it finished, but
broke the format).

Usage:
    result = parse_program(answer, task.entry_files, backend.last_usage.finish_reason)
    if result.ok:
        result.files                                 # {"records.py": b"..."}
    else:
        str(result.failure)                          # "malformed/unlabeled_block: line 40: ..."
"""

from __future__ import annotations

import contextlib
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal

Category = Literal["truncated", "malformed"]
Reason = Literal[
    "max_tokens",  # truncated
    "no_code",  # no fenced block at all
    "unclosed_block",  # a block is still open at the end of the answer
    "unlabeled_block",  # a fence without `file=` (e.g. ```python or ```)
    "bad_label",  # mentions file= but isn't exactly `python file=<path>`
    "bad_path",  # absolute, '..', backslash, quotes or not normalized
    "not_allowed",  # a path outside the allowed files
    "duplicate",  # the same path in two blocks
    "missing_file",  # an allowed file with no block
]

# An opening or closing fence: three or more backticks at the start of a line.
_FENCE = re.compile(r"^(`{3,})(.*)$")
_LABEL = re.compile(r"^python file=(\S+)$")


@dataclass(frozen=True)
class ParseFailure:
    """Describe why a model response could not be parsed as a program."""

    category: Category
    reason: Reason
    detail: str

    def __str__(self) -> str:
        """Render as `category/reason: detail`."""
        # The form stored in the candidates table's parse_error column.
        return f"{self.category}/{self.reason}: {self.detail}"


@dataclass(frozen=True)
class ParseResult:
    """Hold parsed files on success or a structured failure on rejection."""

    files: dict[str, bytes] | None  # set when parsing succeeded
    failure: ParseFailure | None  # set when it didn't

    @property
    def ok(self) -> bool:
        """Whether parsing produced a complete allowed-file mapping."""
        return self.failure is None


def parse_program(
    text: str,
    allowed_files: Sequence[str],
    finish_reason: str | None = None,
    *,
    require_all: bool = True,
) -> ParseResult:
    """Extract the allowed files from a model answer, preserving their exact
    contents as UTF-8 bytes.

    require_all=True (writer answers): every allowed file must appear.
    require_all=False (editor replies): any subset, including none, is fine;
    the other rules (labels, paths, allowlist, duplicates) still apply.
    """
    if finish_reason == "length":
        return _fail("truncated", "max_tokens", "the backend stopped at max_tokens")
    try:
        blocks = _blocks(text)
        files: dict[str, bytes] = {}
        for line_no, label, content in blocks:
            path = _path_from_label(label, line_no)
            if path not in allowed_files:
                raise _Failure(
                    "not_allowed", f"line {line_no}: {path!r} is not one of {list(allowed_files)}"
                )
            if path in files:
                raise _Failure("duplicate", f"line {line_no}: {path!r} appears more than once")
            files[path] = content.encode("utf-8")
        if require_all:
            if not blocks:
                raise _Failure("no_code", "the answer has no fenced code block")
            missing = [p for p in allowed_files if p not in files]
            if missing:
                raise _Failure("missing_file", f"no block for {missing}")
    except _Failure as exc:
        return _fail("malformed", exc.reason, exc.detail)
    return ParseResult(files, None)


def render_program(files: dict[str, bytes]) -> str:
    """The inverse of parse_program, in the format the writer prompt asks
    for. Used for prompts that show a program and for tests. Each file must
    be empty or end with a newline to survive the round trip."""
    parts = []
    for path in sorted(files):
        content = files[path].decode("utf-8")
        if content and not content.endswith("\n"):
            content += "\n"  # the closing fence must start its own line
        parts.append(f"```python file={path}\n{content}```\n")
    return "\n".join(parts)


class _Failure(Exception):
    """Internal signal that the answer is malformed; parse_program turns it
    into a ParseResult failure."""

    def __init__(self, reason: Reason, detail: str) -> None:
        """Store the failure reason code and a human-readable detail."""
        self.reason = reason
        self.detail = detail


def _fail(category: Category, reason: Reason, detail: str) -> ParseResult:
    """A failed ParseResult with no files."""
    return ParseResult(None, ParseFailure(category, reason, detail))


def prose_lines(text: str) -> list[str]:
    """The lines outside fenced blocks, stripped (where an editor's commands
    such as RUN_CHECKS live). Lines after an unclosed fence count as code,
    never as prose."""
    prose: list[str] = []
    # On an unclosed block, the prose collected before it is kept.
    with contextlib.suppress(_Failure):
        _blocks(text, prose)
    return [line.strip() for line in prose]


def code_blocks(text: str) -> list[tuple[str, str]]:
    """(info string, content) of every fenced block; raises ValueError for a
    block that is never closed."""
    try:
        return [(info, content) for _, info, content in _blocks(text)]
    except _Failure as exc:
        raise ValueError(exc.detail) from None


_UNLABELED = {"", "python", "py", "python3"}


def label_single_block(text: str, path: str) -> str:
    """The text with its only fenced block labelled `python file=<path>`
    when it has exactly one block and that block has no label (```python or
    ```); otherwise the text unchanged. For an editor that may change one
    file and leaves the label out."""
    try:
        blocks = _blocks(text)
    except _Failure:
        return text
    if len(blocks) != 1 or blocks[0][1].lower() not in _UNLABELED:
        return text
    lines = text.split("\n")
    ticks = _FENCE.match(lines[blocks[0][0] - 1].rstrip("\r")).group(1)
    lines[blocks[0][0] - 1] = f"{ticks}python file={path}"
    return "\n".join(lines)


def _blocks(text: str, prose: list[str] | None = None) -> list[tuple[int, str, str]]:
    """(line number, info string, content) for every fenced block; lines
    outside blocks are appended to `prose` if given.

    Lines are split on "\\n" only. str.splitlines would also split on form
    feeds and Unicode line separators inside the code, changing its bytes.
    A trailing "\\r" is ignored when recognizing fences, so CRLF answers
    work, but kept in the content.
    """
    lines = text.split("\n")
    blocks = []
    i = 0
    while i < len(lines):
        opening = _FENCE.match(lines[i].rstrip("\r"))
        if opening is None:
            if prose is not None:
                prose.append(lines[i])
            i += 1
            continue
        ticks, info = opening.group(1), opening.group(2).strip()
        start = i + 1
        # CommonMark: a block closes at a line of at least as many backticks
        # and nothing else. Longer fences let code contain ``` lines.
        close = re.compile(rf"^`{{{len(ticks)},}}\s*$")
        end = start
        while end < len(lines) and close.match(lines[end].rstrip("\r")) is None:
            end += 1
        if end == len(lines):
            raise _Failure("unclosed_block", f"line {i + 1}: block is never closed")
        content = "\n".join(lines[start:end])
        blocks.append((i + 1, info, content + "\n" if end > start else ""))
        i = end + 1
    return blocks


def _path_from_label(info: str, line_no: int) -> str:
    """The file path from a block's `python file=<path>` info string.

    Raises _Failure for a missing or malformed label, or for a path that is
    absolute, climbs with `..`, holds a backslash or quote, or is not in
    normalized POSIX form.
    """
    label = _LABEL.match(info)
    if label is None:
        if "file=" in info:
            raise _Failure(
                "bad_label", f"line {line_no}: expected `python file=<path>`, got {info!r}"
            )
        raise _Failure("unlabeled_block", f"line {line_no}: block has no file= label ({info!r})")
    path = label.group(1)
    p = PurePosixPath(path)
    if (
        p.is_absolute()
        or ".." in p.parts
        or "\\" in path
        or any(q in path for q in "\"'`")
        or str(p) != path
    ):
        raise _Failure("bad_path", f"line {line_no}: unsafe or non-normalized path {path!r}")
    return path
