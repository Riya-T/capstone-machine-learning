"""Experiment settings: loads a YAML config into frozen, checked dataclasses.

Every model, budget, seed, task list and path comes from the config. The
loader is strict: an unknown key, a missing key or a wrong type is an error,
so a typo can't silently change an experiment.

Usage:
    from harness.config import load_config
    cfg = load_config("configs/mock.yaml")           # follows `extends`, checks everything
    cfg.writer.backend.model, cfg.tasks.dir          # typed, read-only settings
    cfg.config_hash, cfg.component_hash(cfg.editor)  # used to key stored results
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import types
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Annotated, Any, Literal, Union, get_args, get_origin, get_type_hints

import yaml

SCHEMA_VERSION = 1


class ConfigError(ValueError):
    """Raised for any invalid configuration; the message names the offending key."""


class PathKind(Enum):
    """Distinguish paths that must exist from paths created by the pipeline."""

    INPUT = "input"  # must exist when the config is loaded
    OUTPUT = "output"  # created later by the pipeline; may not exist yet


# Paths are written relative to the config file and resolved to absolute
# paths on load. The Annotated tag tells the loader whether to require that
# the path already exists.
InputPath = Annotated[Path, PathKind.INPUT]
OutputPath = Annotated[Path, PathKind.OUTPUT]

# Fields carrying this metadata are set by the loader, never read from YAML,
# and excluded from hashes.
_INTERNAL = {"internal": True}


# --- schema -----------------------------------------------------------------


@dataclass(frozen=True)
class SequenceLengths:
    """Number of changes per sequence, by split. Proposal: training uses
    sequences of two changes; evaluation uses three."""

    train: int
    dev: int
    eval: int

    def __post_init__(self) -> None:
        """Require a positive sequence length for every split."""
        for split in ("train", "dev", "eval"):
            _require_positive(getattr(self, split), split)


@dataclass(frozen=True)
class TasksConfig:
    """Select task files, splits, sequence lengths, and optional run limits."""

    dir: InputPath
    include: tuple[str, ...]
    sequence_length: SequenceLengths
    sequences_per_task: int  # proposal: two different change sequences
    # Every change's `kind` must be one of change_kinds. Kinds in
    # eval_only_kinds may appear only in eval tasks, and every eval task must
    # use at least one, so evaluation tests kinds of change the writer was
    # never trained or calibrated on (proposal: "new kinds of changes").
    change_kinds: tuple[str, ...]
    eval_only_kinds: tuple[str, ...]
    # Edit and score only each task's first N sequences (None: all). Not part
    # of any result key: a trial on s1 is the same whether s2 also runs.
    max_sequences: int | None = None
    # Edit and score only each task's first N distinct passing programs, in
    # sample order (None: all). With more writer samples than this, hard
    # tasks still reach N passing programs while editing cost stays bounded.
    # Not part of any result key, like max_sequences.
    max_programs: int | None = None

    def __post_init__(self) -> None:
        """Reject duplicate task ids and change kinds, eval-only kinds that are
        not change kinds, and non-positive counts or limits."""
        # Whether each listed task exists is checked by the registry.
        if len(set(self.include)) != len(self.include):
            raise ConfigError("include: contains duplicate task ids")
        _require_positive(self.sequences_per_task, "sequences_per_task")
        if not self.change_kinds or len(set(self.change_kinds)) != len(self.change_kinds):
            raise ConfigError("change_kinds: must be a non-empty list without duplicates")
        unknown = sorted(set(self.eval_only_kinds) - set(self.change_kinds))
        if unknown:
            raise ConfigError(f"eval_only_kinds: not in change_kinds: {unknown}")
        if self.max_sequences is not None:
            _require_positive(self.max_sequences, "max_sequences")
        if self.max_programs is not None:
            _require_positive(self.max_programs, "max_programs")


@dataclass(frozen=True)
class BackendConfig:
    """Configure a model backend, generation limits, and retry behavior."""

    kind: Literal["openai_compat", "mock"]
    model: str
    temperature: float
    max_tokens: int
    # openai_compat only: the server's address, e.g. http://localhost:8000/v1.
    # Our models run on our own servers, so no API key is sent.
    base_url: str | None = None
    request_timeout_s: float = 600.0
    # Retries cover transient failures only: connection errors, 429 and 5xx.
    # The wait doubles after each attempt: backoff, 2 * backoff, ...
    max_retries: int = 2
    retry_backoff_s: float = 2.0
    # mock only: YAML file of response rules (see backends.MockBackend).
    fixtures: InputPath | None = None

    def __post_init__(self) -> None:
        """Check the fields each backend kind needs (base_url for openai_compat,
        fixtures for mock) and the ranges of the generation and retry settings."""
        if self.kind == "openai_compat":
            if not self.base_url:
                raise ConfigError("base_url: required when kind is openai_compat")
            if self.fixtures is not None:
                raise ConfigError("fixtures: only valid when kind is mock")
        if self.kind == "mock" and self.fixtures is None:
            raise ConfigError("fixtures: required when kind is mock")
        if self.temperature < 0:
            raise ConfigError("temperature: must be >= 0")
        _require_positive(self.max_tokens, "max_tokens")
        _require_positive(self.request_timeout_s, "request_timeout_s")
        if self.max_retries < 0:
            raise ConfigError("max_retries: must be >= 0")
        if self.retry_backoff_s < 0:
            raise ConfigError("retry_backoff_s: must be >= 0")


@dataclass(frozen=True)
class WriterConfig:
    """Configure writer sampling, prompt templates, and optional design hints."""

    backend: BackendConfig
    samples_per_task: int  # proposal: up to 8 candidates per training task
    # string.Template file with exactly $entry_files, $spec and $public_checks.
    # The hash covers the path only; the store keys candidates by the template's
    # contents (see registry.prompt_version).
    prompt_template: InputPath
    # Design hints for drawing candidates that differ in design: sample i is
    # sent the prompt with hint i mod len(design_hints) added as a "Design"
    # section (an empty hint sends the plain prompt). Candidates are still
    # keyed, and pairs still carry, the plain prompt, so a writer trained on
    # them learns the preferred designs without being told. Left out of the
    # writer key when empty, so earlier samples keep their key. A hint's
    # $later_changes is replaced by the task's change requests (foresight.py);
    # the key covers the hint, not the requests it is filled with.
    design_hints: tuple[str, ...] = ()
    # Foresight's fallback (foresight.py): a sample sent a non-empty hint is
    # then sent this text as the Design section instead, with $program
    # replaced by the program of its first answer (and $later_changes as
    # above), and the candidate is the program of this second answer. Left
    # out of the writer key when empty.
    prune_prompt: str = ""
    # The other way to pare a hinted sample's program down: delete what only
    # the task's later changes name (foresight.prune_program), with no second
    # call. Left out of the writer key when false.
    prune_names: bool = False
    # A fresh draw of samples from the same writer: sample i is drawn with
    # the seed and design hint of sample first_sample + i, and stored as
    # sample i under a writer key that includes first_sample, so every reader
    # reads it like any other collection. With first_sample 16 and 16 samples
    # per task, that is samples 16 to 31. Left out of the writer key when 0.
    first_sample: int = 0

    def __post_init__(self) -> None:
        """Check the sample counts and that at most one pruning mode is set."""
        _require_positive(self.samples_per_task, "samples_per_task")
        if self.first_sample < 0:
            raise ConfigError("first_sample: must be >= 0")
        if self.prune_prompt and self.prune_names:
            raise ConfigError("writer: set prune_prompt or prune_names, not both")


@dataclass(frozen=True)
class EditorBudget:
    """Bound an editor attempt by turns, tokens, and wall-clock time."""

    max_turns: int
    max_total_tokens: int
    wall_time_s: float

    def __post_init__(self) -> None:
        """Require every budget limit to be positive."""
        _require_positive(self.max_turns, "max_turns")
        _require_positive(self.max_total_tokens, "max_total_tokens")
        _require_positive(self.wall_time_s, "wall_time_s")


# Editor settings for other editors' reply habits (EditorConfig). Each is left
# out of every key while off, so results from before they existed keep theirs.
REPLY_FIXES = ("strip_leading_whitespace", "label_single_block", "check_every_reply")


@dataclass(frozen=True)
class EditorConfig:
    """Configure the editing protocol, prompt, budgets, and reply handling."""

    backend: BackendConfig
    # The editor turn loop (collection/editor.py); a different scaffold would
    # be a new Literal value.
    scaffold: Literal["turn_loop"]
    budget: EditorBudget
    reps: int  # repetitions per (candidate, sequence); proposal: 3
    # Editor instructions: a string.Template file using exactly $request,
    # $files, $feedback, $history, $allowed_files and $turns_left. The editor
    # key hashes its contents.
    prompt_template: InputPath
    # Each turn's prompt is rebuilt from scratch and must stay under this many
    # characters (the model's context is limited); a program too large to fit
    # ends the step as budget_exhausted.
    max_prompt_chars: int
    # Check output shown to the editor is cut to this many characters.
    max_check_output_chars: int
    # What the editor sees of the program (collection/view.py): "none", or
    # "strip_comments" for the comment ablation, which removes comments and
    # docstrings before a sequence's first step, or "obscure" for the
    # readability control, which also renames private names and local
    # variables to meaningless ones. Being in this section puts it in the
    # editor key, so they never share trials.
    view_transform: Literal["none", "strip_comments", "obscure"] = "none"
    # How many of the editor's latest turns are summarized in each prompt, one
    # line each (0 shows none). Bounded, so the prompt still can't grow.
    history_turns: int = 3
    # How the editor sends its changes (collection/editor.py): "whole_file",
    # complete new file contents (prompts/editor_v2.md), "search_replace",
    # SEARCH/REPLACE edits of the current files (models/patch.py,
    # prompts/editor_patch_v1.md), or "functions", complete functions and
    # methods spliced in by name, with the program shown as an outline whose
    # function bodies stay hidden until the editor opens them
    # (models/outline.py, prompts/editor_outline.md). The prompt template
    # must match. The default is left out of the editor key, so results
    # collected before this setting existed keep their key.
    edit_format: Literal["whole_file", "search_replace", "functions"] = "whole_file"
    # Remove the whitespace before a reply's first character before reading
    # it. DeepSeek-Coder-V2 starts every reply with a space (" ```python
    # file=..."), and a fence must start its line, so its code and the
    # commands after it were never read. Off by default and then left out of
    # the editor key, so the Qwen editor's results keep their key.
    strip_leading_whitespace: bool = False
    # When the editor may change exactly one file, a reply whose only code
    # block has no file= label (```python) counts as that file. Phi-4 leaves
    # the label out. Off by default and then left out of the editor key.
    label_single_block: bool = False
    # A reply that sends code but no command is checked as if it ended with
    # RUN_CHECKS. Phi-4 and Gemma 3 rarely send a command even when reminded;
    # the Qwen editor sends RUN_CHECKS by the next turn. Off by default and
    # then left out of the editor key.
    check_every_reply: bool = False

    def __post_init__(self) -> None:
        """Check the rep count, history length and prompt / output size limits."""
        _require_positive(self.reps, "reps")
        if self.history_turns < 0:
            raise ConfigError(f"history_turns: must be >= 0, got {self.history_turns}")
        _require_positive(self.max_prompt_chars, "max_prompt_chars")
        _require_positive(self.max_check_output_chars, "max_check_output_chars")


@dataclass(frozen=True)
class SandboxConfig:
    """Set container image, resource limits, and writable scratch-space limits."""

    # Image tag. Results are keyed by the image's content id, resolved by the
    # runner at start-up, so rebuilding under the same tag can't reuse stale
    # results.
    image: str
    timeout_s: float  # wall clock per run, container start-up included
    memory: str  # docker syntax, e.g. "512m"; swap is disabled
    cpus: float
    pids_limit: int
    tmpfs_size: str  # docker syntax, e.g. "64m"; the only writable scratch space
    output_cap_bytes: int  # stdout and stderr are each cut to this size
    file_size_limit_bytes: int = 16 * 1024 * 1024  # largest file a run may write
    # Directory with the Dockerfile; lets the runner build a missing image.
    build_context: InputPath | None = None

    def __post_init__(self) -> None:
        """Require the timeout and every resource limit to be positive."""
        _require_positive(self.timeout_s, "timeout_s")
        _require_positive(self.cpus, "cpus")
        _require_positive(self.pids_limit, "pids_limit")
        _require_positive(self.output_cap_bytes, "output_cap_bytes")
        _require_positive(self.file_size_limit_bytes, "file_size_limit_bytes")


@dataclass(frozen=True)
class TiebreakConfig:
    """Partial credit breaks ties of the rule (collection/partial_credit.py):
    two programs the rule ties are paired if their partial-credit totals,
    summed over sequences and reps, differ by at least min_gap."""

    min_gap: float
    # Existing-behaviour tests count this many times as much as new-feature ones.
    existing_weight: float = 2.0

    def __post_init__(self) -> None:
        """Require a positive gap and existing-test weight."""
        _require_positive(self.min_gap, "tiebreak.min_gap")
        _require_positive(self.existing_weight, "tiebreak.existing_weight")


@dataclass(frozen=True)
class PartialCreditConfig:
    """Settings for ranking pairs by the full partial-credit score."""

    min_gap: float
    existing_weight: float = 2.0

    def __post_init__(self) -> None:
        """Require a positive gap and existing-test weight."""
        _require_positive(self.min_gap, "partial_credit.min_gap")
        _require_positive(self.existing_weight, "partial_credit.existing_weight")


@dataclass(frozen=True)
class ScorerConfig:
    """Choose preference ranking, pair selection, and optional tie-breaking."""

    # Validated against the scorer's rule registry when the scorer is built,
    # not here, so adding a rule never requires touching the config schema.
    rule: str
    pairing_mode: Literal["all_pairs", "best_vs_worst"]
    per_task_cap: int | None = None  # max pairs per task; None = no cap
    # A pair needs the chosen program's trials to complete at least this many
    # more changes than the rejected one's, summed over sequences and reps.
    # 1 keeps every decided comparison.
    min_step_gap: int = 1
    # Ablations computed from stored results without new model calls:
    max_changes: int | None = None  # truncate trial scores to this many changes
    reps: tuple[int, ...] | None = None  # use only these rep indices
    # None: ties give no pair. Needs every failed step's hidden-test counts.
    tiebreak: TiebreakConfig | None = None
    # Full partial-credit ranking; opt-in and separate from the coarse gap.
    partial_credit: PartialCreditConfig | None = None

    def __post_init__(self) -> None:
        """Check the step gap and optional caps are positive and any listed reps
        are non-negative indices."""
        _require_positive(self.min_step_gap, "min_step_gap")
        if self.per_task_cap is not None:
            _require_positive(self.per_task_cap, "per_task_cap")
        if self.max_changes is not None:
            _require_positive(self.max_changes, "max_changes")
        if self.reps is not None and (not self.reps or min(self.reps) < 0):
            raise ConfigError("reps: must be a non-empty list of rep indices >= 0")


@dataclass(frozen=True)
class ExecutionConfig:
    """How the work is run, not what it computes. Nothing here is part of a
    result key, so changing it never invalidates stored results."""

    # Sandbox containers run at the same time (each limited by the sandbox
    # section's cpus and memory).
    sandbox_workers: int = 1
    # Container runtime: docker, or apptainer for hosts without Docker (the
    # Nexus cluster). The runtime reaches result keys only through the image
    # id, and the two runtimes' ids never match, so their results are never
    # mixed (memory and CPU limits work differently; see sandbox/apptainer.py).
    sandbox_runtime: Literal["docker", "apptainer"] = "docker"
    # apptainer only: the SIF image file. Built from sandbox.def in
    # sandbox.build_context if missing. Its sha256 is the image id, so keep
    # the file: a rebuild gives new result keys.
    apptainer_image: OutputPath | None = None

    def __post_init__(self) -> None:
        """Check the worker count and that apptainer_image is set exactly when
        the sandbox runtime is apptainer."""
        _require_positive(self.sandbox_workers, "sandbox_workers")
        if self.sandbox_runtime == "apptainer" and self.apptainer_image is None:
            raise ConfigError("apptainer_image: required when sandbox_runtime is apptainer")
        if self.sandbox_runtime == "docker" and self.apptainer_image is not None:
            raise ConfigError("apptainer_image: only valid when sandbox_runtime is apptainer")


@dataclass(frozen=True)
class ExperimentConfig:
    """Resolved immutable settings for one collection or evaluation run."""

    schema_version: int
    name: str
    seed: int  # base seed; per-call seeds are derived from it
    allow_dirty: bool  # allow runs from a git tree with uncommitted changes
    runs_dir: OutputPath
    tasks: TasksConfig
    writer: WriterConfig
    editor: EditorConfig
    sandbox: SandboxConfig
    scorer: ScorerConfig
    execution: ExecutionConfig = field(default_factory=ExecutionConfig)
    # Directory of the entry config file; paths are hashed relative to it so
    # the same experiment hashes identically on the laptop and on the 5090.
    base_dir: Path = field(default=Path("."), metadata=_INTERNAL)

    def __post_init__(self) -> None:
        """Reject a config written for a different schema version."""
        if self.schema_version != SCHEMA_VERSION:
            raise ConfigError(
                f"schema_version: expected {SCHEMA_VERSION}, got {self.schema_version}"
            )

    def to_dict(self) -> dict[str, Any]:
        """The full resolved config as JSON-ready data, for run logs."""
        return canonical(self, self.base_dir)

    @property
    def config_hash(self) -> str:
        """Return the stable hash of the complete resolved configuration."""
        return stable_hash(self, self.base_dir)

    def component_hash(self, part: Any) -> str:
        """Hash one section (e.g. self.editor) so results keyed by it are only
        invalidated by changes to that section, not to unrelated ones."""
        return stable_hash(part, self.base_dir)


def _require_positive(value: float, where: str) -> None:
    """Raise ConfigError naming `where` unless `value` is greater than zero."""
    if value <= 0:
        raise ConfigError(f"{where}: must be > 0, got {value}")


# --- loading ----------------------------------------------------------------


def load_config(path: str | os.PathLike[str]) -> ExperimentConfig:
    """Load an experiment config, following `extends` and resolving paths."""
    entry = Path(path).resolve()
    raw = _load_with_extends(entry, seen=())
    base_dir = entry.parent
    cfg = _build(ExperimentConfig, raw, where="", base_dir=base_dir)
    return dataclasses.replace(cfg, base_dir=base_dir)


def _load_with_extends(path: Path, seen: tuple[Path, ...]) -> dict[str, Any]:
    """Read a YAML mapping; if it has `extends: parent.yaml`, deep-merge it
    over the parent. The `extends` key is dropped, so two configs that resolve
    to the same values hash the same no matter how they were split into files.
    """
    if path in seen:
        chain = " -> ".join(p.name for p in (*seen, path))
        raise ConfigError(f"extends: cycle detected: {chain}")
    if not path.is_file():
        raise ConfigError(f"config file not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name}: top level must be a mapping")

    parent_name = data.pop("extends", None)
    if parent_name is None:
        return data
    if not isinstance(parent_name, str):
        raise ConfigError(f"{path.name}: extends must be a file name")
    parent = (path.parent / parent_name).resolve()
    # All paths resolve relative to the entry config's directory. Keeping a
    # whole extends chain in one directory means that rule never surprises.
    if parent.parent != path.parent:
        raise ConfigError(f"{path.name}: extends must name a file in the same directory")
    return _deep_merge(_load_with_extends(parent, (*seen, path)), data)


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Mappings merge key by key; anything else (lists, scalars) is replaced."""
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def parse_dataclass(cls: type, data: Any, *, base_dir: Path, where: str = "") -> Any:
    """Build dataclass `cls` from YAML data with the same strict checks as
    configs. Relative paths resolve against `base_dir`. The registry uses
    this for task manifests."""
    return _build(cls, data, where, base_dir)


def _build(cls: type, data: Any, where: str, base_dir: Path) -> Any:
    """Construct dataclass `cls` from a mapping, checking keys and types."""
    if not isinstance(data, dict):
        raise ConfigError(f"{where or 'config'}: expected a mapping")
    hints = get_type_hints(cls, include_extras=True)
    fields = {f.name: f for f in dataclasses.fields(cls) if not f.metadata.get("internal")}

    unknown = sorted(set(data) - set(fields))
    if unknown:
        raise ConfigError(f"{_join(where, unknown[0])}: unknown key")

    kwargs = {}
    for name, f in fields.items():
        key = _join(where, name)
        if name in data:
            kwargs[name] = _convert(data[name], hints[name], key, base_dir)
        elif f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING:
            raise ConfigError(f"{key}: missing required key")
    try:
        return cls(**kwargs)
    except ConfigError as exc:
        # __post_init__ messages use the section's own name; prefix the
        # full location so errors in nested sections are easy to find.
        raise ConfigError(f"{where + ': ' if where else ''}{exc}") from None


def _convert(value: Any, tp: Any, where: str, base_dir: Path) -> Any:
    """Check `value` against type annotation `tp` and convert it."""
    origin = get_origin(tp)

    if origin is Annotated:
        inner, kind = get_args(tp)[:2]
        if inner is not Path:
            raise TypeError(f"unsupported annotated type at {where}")
        return _convert_path(value, kind, where, base_dir)

    if origin in (Union, types.UnionType):
        args = get_args(tp)
        if value is None and type(None) in args:
            return None
        (non_none,) = [a for a in args if a is not type(None)]  # only `X | None`
        return _convert(value, non_none, where, base_dir)

    if origin is Literal:
        allowed = get_args(tp)
        if value not in allowed:
            raise ConfigError(f"{where}: must be one of {list(allowed)}, got {value!r}")
        return value

    if origin is dict:
        key_type, value_type = get_args(tp)
        assert key_type is str, "only dict[str, X] is supported"
        if not isinstance(value, dict):
            raise ConfigError(f"{where}: expected a mapping")
        return {str(k): _convert(v, value_type, f"{where}.{k}", base_dir) for k, v in value.items()}

    if origin is tuple:
        item_type, ellipsis = get_args(tp)
        assert ellipsis is Ellipsis, "only tuple[X, ...] is supported"
        if not isinstance(value, list):
            raise ConfigError(f"{where}: expected a list")
        return tuple(_convert(v, item_type, f"{where}[{i}]", base_dir) for i, v in enumerate(value))

    if dataclasses.is_dataclass(tp):
        return _build(tp, value, where, base_dir)

    # bool is a subclass of int in Python, so `True` would pass an int check;
    # reject it explicitly for int and float fields.
    if tp is bool:
        if not isinstance(value, bool):
            raise ConfigError(f"{where}: expected true/false, got {value!r}")
        return value
    if tp is int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"{where}: expected an integer, got {value!r}")
        return value
    if tp is float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError(f"{where}: expected a number, got {value!r}")
        return float(value)
    if tp is str:
        if not isinstance(value, str):
            raise ConfigError(f"{where}: expected a string, got {value!r}")
        return value

    raise TypeError(f"unsupported config field type {tp!r} at {where}")


def _convert_path(value: Any, kind: PathKind, where: str, base_dir: Path) -> Path:
    """Resolve a path string against `base_dir`; an INPUT path must exist.
    Raises ConfigError for a non-string or empty value or a missing input."""
    if not isinstance(value, str) or not value:
        raise ConfigError(f"{where}: expected a path string, got {value!r}")
    path = (base_dir / value).resolve()  # absolute values pass through unchanged
    if kind is PathKind.INPUT and not path.exists():
        raise ConfigError(f"{where}: path does not exist: {path}")
    return path


def _join(where: str, key: str) -> str:
    """Dotted key path for error messages: `editor` + `reps` -> `editor.reps`."""
    return f"{where}.{key}" if where else key


# --- hashing ----------------------------------------------------------------


def canonical(obj: Any, base_dir: Path) -> Any:
    """Convert config objects to plain JSON data.

    Paths become relative to `base_dir` (POSIX separators), so the result
    doesn't depend on where the repository is checked out.
    """
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {
            f.name: canonical(getattr(obj, f.name), base_dir)
            for f in dataclasses.fields(obj)
            if not f.metadata.get("internal")
        }
    if isinstance(obj, Path):
        return Path(os.path.relpath(obj, base_dir)).as_posix()
    if isinstance(obj, (tuple, list)):
        return [canonical(v, base_dir) for v in obj]
    if isinstance(obj, dict):
        return {str(k): canonical(v, base_dir) for k, v in obj.items()}
    return obj


def stable_hash(obj: Any, base_dir: Path) -> str:
    """sha256 of the canonical JSON form.

    YAML key order never reaches this point: `canonical` emits dataclass
    fields in declaration order. sort_keys guards the other direction, so
    reordering fields in this module (a harmless refactor) doesn't change
    every hash and orphan stored results.
    """
    text = json.dumps(
        canonical(obj, base_dir), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
