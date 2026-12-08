"""Sandbox runner: runs generated programs and their tests in Docker.

Generated code never runs on the host. Each run gets a fresh container that:
- has no network;
- runs as the host user (never root) with all extra privileges removed;
- sees the code read-only at /work, with a small /tmp for scratch and /out
  for result files;
- is limited in memory, CPUs, processes, file size and time;
- is always removed afterwards, along with anything still running in it.

A misbehaving program never makes the runner raise. When Docker itself
fails, the result is "infra_error", which must never count against the
program.

Hosts without Docker use the Apptainer runner in sandbox/apptainer.py,
which has the same interface; make_runner picks one from the config.

Usage:
    runner = make_runner(cfg, owner=run_id)   # or SandboxRunner(cfg.sandbox, owner=...)
    runner.ensure_image()            # build the image if it's missing
    runner.sweep()                   # remove containers left by a crashed run
    result = runner.run(RunRequest(
        files={"records.py": program, "tests/test_x.py": tests},
        command=["python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                 "--junitxml=/out/report.xml", "tests"],
    ))
    result.status, result.exit_code, result.stdout, result.out_files["report.xml"]
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import threading
import time
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import IO, Literal, Protocol

from ..config import ExperimentConfig, SandboxConfig

Status = Literal["ok", "nonzero_exit", "timeout", "oom", "infra_error"]

NOBODY = "65534:65534"  # nobody:nogroup in the Debian-based image
LABEL = "harness.sandbox"  # every sandbox container carries this label
SIGKILL_EXIT = 128 + 9  # exit status of a process killed by SIGKILL
STATUS_FILE = ".sandbox_exit"  # written to /out by the wrapper; not a program output

# Runs the program, then records its exit code and the cgroup's oom_kill
# count in /out/.sandbox_exit. Docker's own OOMKilled flag is unreliable:
# it comes from an asynchronous event that is lost when the container exits
# and its cgroup disappears first (measured: 8 of 80 OOM kills unflagged with
# 8 containers running). The kernel's counter in memory.events is exact.
# Where the counter can't be read (e.g. cgroup v1 hosts) it writes "-" for
# unknown, and the runner relies on Docker's flag alone.
_WRAPPER = (
    '"$@"; rc=$?; oom=-; '
    '{ while read -r key value; do [ "$key" = oom_kill ] && oom=$value; done '
    "< /sys/fs/cgroup/memory.events; } 2>/dev/null; "
    'echo "$rc $oom" > /out/' + STATUS_FILE + "; "
    'exit "$rc"'
)
# Seconds to wait for Docker housekeeping commands (inspect, kill, rm).
_DOCKER_CMD_TIMEOUT = 60


class SandboxError(RuntimeError):
    """The sandbox can't be set up at all (e.g. the image can't be built)."""


class Runner(Protocol):
    """What callers use of a runner; SandboxRunner (Docker) and
    ApptainerRunner both provide it."""

    def ensure_image(self) -> str:
        """Ensure the configured image exists and return its content identity."""
        ...

    @property
    def image_id(self) -> str:
        """Return the image content identity, building it if needed."""
        ...

    def existing_image_id(self) -> str | None:
        """Return the local image identity without building the image."""
        ...

    def run(self, request: RunRequest) -> RunResult:
        """Execute a command in the isolated sandbox."""
        ...

    def sweep(self) -> int:
        """Remove abandoned containers owned by this runner."""
        ...


def make_runner(cfg: ExperimentConfig, owner: str = "harness") -> Runner:
    """The runner for cfg.execution.sandbox_runtime."""
    if cfg.execution.sandbox_runtime == "apptainer":
        from .apptainer import ApptainerRunner  # imports this module

        assert cfg.execution.apptainer_image is not None  # checked by the config
        return ApptainerRunner(cfg.sandbox, cfg.execution.apptainer_image)
    return SandboxRunner(cfg.sandbox, owner=owner)


@dataclass(frozen=True)
class RunRequest:
    """Files, command, and optional timeout for one sandbox execution."""

    files: Mapping[str, bytes]  # relative path -> contents, placed under /work
    command: Sequence[str]  # run with /work as the working directory
    timeout_s: float | None = None  # overrides the config's timeout_s


@dataclass(frozen=True)
class RunResult:
    """Sandbox status, output streams, files, and resource metadata."""

    status: Status
    exit_code: int | None
    stdout: str
    stderr: str
    stdout_truncated: bool
    stderr_truncated: bool
    out_files: dict[str, bytes]  # everything the run wrote under /out
    wall_s: float
    detail: str = ""  # what went wrong, for infra_error
    # Short code for an infra_error, for counting by cause: docker_create,
    # docker_inspect, container_error or unexplained_sigkill.
    infra_cause: str = ""
    command: tuple[str, ...] = field(default=(), repr=False)


class SandboxRunner:
    """Run programs in resource-limited Docker containers."""

    def __init__(self, cfg: SandboxConfig, owner: str = "harness") -> None:
        """Store the sandbox config and the owner label for this runner's
        containers. The image id is looked up lazily on first use."""
        self.cfg = cfg
        # A second label scopes sweep() to this owner's containers, so two
        # runs (or a test session) never remove each other's containers.
        self.owner = owner
        self._image_id: str | None = None

    # -- image --

    def ensure_image(self) -> str:
        """Return the image's content id, building it from build_context if
        the tag doesn't exist yet."""
        image_id = self._inspect_image()
        if image_id is None:
            if self.cfg.build_context is None:
                raise SandboxError(f"image {self.cfg.image} not found and no build_context set")
            build = _docker(
                ["build", "-q", "-t", self.cfg.image, str(self.cfg.build_context)], timeout=1800
            )
            if build.returncode != 0:
                raise SandboxError(f"building {self.cfg.image} failed:\n{build.stderr[-2000:]}")
            image_id = self._inspect_image()
            if image_id is None:
                raise SandboxError(f"image {self.cfg.image} still missing after build")
        self._image_id = image_id
        return image_id

    @property
    def image_id(self) -> str:
        """Content id of the image (sha256:...). Results must be keyed by
        this, not by the tag: a rebuild under the same tag changes it."""
        return self._image_id or self.ensure_image()

    def existing_image_id(self) -> str | None:
        """The image's content id if it exists locally; never builds it."""
        return self._inspect_image()

    def _inspect_image(self) -> str | None:
        """The configured image tag's content id, or None if Docker has no such
        image (or cannot be reached)."""
        result = _docker(["image", "inspect", "--format", "{{.Id}}", self.cfg.image])
        return result.stdout.strip() if result.returncode == 0 else None

    # -- running --

    def run(self, request: RunRequest) -> RunResult:
        """Execute the request in a fresh container and capture its outputs."""
        timeout = request.timeout_s if request.timeout_s is not None else self.cfg.timeout_s
        name = f"harness-{uuid.uuid4().hex[:16]}"
        start = time.monotonic()
        # ignore_cleanup_errors: a leftover temp file must never turn into
        # an exception after the result is known.
        with tempfile.TemporaryDirectory(
            prefix="harness-sandbox-", ignore_cleanup_errors=True
        ) as tmp:
            work, out = Path(tmp) / "work", Path(tmp) / "out"
            _write_files(work, request.files)
            out.mkdir()
            if _container_user() == NOBODY:
                os.chmod(out, 0o777)  # let nobody write to the host user's dir
            command = self.create_command(name, work, out, request.command)
            created = _docker(command[1:])
            if created.returncode != 0:
                return _infra(
                    "docker_create",
                    f"docker create failed: {created.stderr.strip()}",
                    start,
                    command,
                )
            try:
                return self._start(name, timeout, start, out, command)
            finally:
                # Removing the container kills every process still in it.
                _docker(["rm", "-f", name])

    def create_command(self, name: str, work: Path, out: Path, command: Sequence[str]) -> list[str]:
        """The full `docker create` command line; separate so the security
        flags can be checked without Docker."""
        c = self.cfg
        return [
            "docker", "create",
            "--name", name,
            # Never fetch an image from a registry: a missing image is an
            # infra_error at once, and nothing unexpected is downloaded.
            "--pull", "never",
            "--label", f"{LABEL}=1",
            "--label", f"{LABEL}.owner={self.owner}",
            "--network", "none",
            "--user", _container_user(),
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--read-only",
            "--tmpfs", f"/tmp:rw,nosuid,nodev,noexec,size={c.tmpfs_size}",
            "--mount", f"type=bind,src={work},dst=/work,readonly",
            "--mount", f"type=bind,src={out},dst=/out",
            "--workdir", "/work",
            "--memory", c.memory,
            "--memory-swap", c.memory,  # equal to --memory: no swap
            "--cpus", str(c.cpus),
            "--pids-limit", str(c.pids_limit),
            "--ulimit", f"fsize={c.file_size_limit_bytes}",
            # tini as PID 1 reaps zombie processes left by the program.
            "--init",
            # Output is captured through the attached streams; no log file
            # on the Docker host can grow without bound.
            "--log-driver", "none",
            "--env", "PYTHONDONTWRITEBYTECODE=1",
            "--env", "PYTHONUNBUFFERED=1",  # output written before a kill is kept
            "--env", "PYTHONHASHSEED=0",  # set and dict-of-str order is reproducible
            "--env", "HOME=/tmp",
            "--env", "HYPOTHESIS_STORAGE_DIRECTORY=/tmp/.hypothesis",
            self.image_id,
            "sh", "-c", _WRAPPER, "sandbox-wrapper",
            *command,
        ]  # fmt: skip

    def _start(
        self, name: str, timeout: float, start: float, out: Path, command: list[str]
    ) -> RunResult:
        """Start the created container attached, kill it at `timeout`, and turn
        its final state and status file into a RunResult. A failed inspect,
        a container error and an unexplained SIGKILL are infra errors."""
        proc = subprocess.Popen(
            ["docker", "start", "--attach", name], stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        cap = self.cfg.output_cap_bytes
        stdout, stderr = _CappedReader(proc.stdout, cap), _CappedReader(proc.stderr, cap)
        timed_out = False
        try:
            proc.wait(timeout=max(0.0, timeout - (time.monotonic() - start)))
        except subprocess.TimeoutExpired:
            timed_out = True
            _docker(["kill", name])
            try:
                proc.wait(timeout=_DOCKER_CMD_TIMEOUT)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        stdout.join()
        stderr.join()
        wall = time.monotonic() - start

        state = _docker(["inspect", "--format", "{{json .State}}", name])
        if state.returncode != 0:
            return _infra(
                "docker_inspect", f"docker inspect failed: {state.stderr.strip()}", start, command
            )
        info = json.loads(state.stdout)
        exit_code = info.get("ExitCode")
        out_files = _read_tree(out)
        oom_kills = _oom_kills(out_files.pop(STATUS_FILE, None))
        status = classify(timed_out, info, oom_kills)
        if status == "infra_error":
            if info.get("Error"):
                return _infra(
                    "container_error", f"container error: {info['Error']}", start, command
                )
            return _infra(
                "unexplained_sigkill",
                "killed by SIGKILL (exit 137), not by timeout or OOM",
                start,
                command,
            )
        return RunResult(
            status=status,
            exit_code=exit_code,
            stdout=stdout.text(),
            stderr=stderr.text(),
            stdout_truncated=stdout.truncated,
            stderr_truncated=stderr.truncated,
            out_files=out_files,
            wall_s=wall,
            command=tuple(command),
        )

    # -- cleanup --

    def sweep(self) -> int:
        """Remove this owner's leftover containers (e.g. after a crash);
        returns how many were removed."""
        listed = _docker(["ps", "-aq", "--filter", f"label={LABEL}.owner={self.owner}"])
        ids = listed.stdout.split()
        if ids:
            _docker(["rm", "-f", *ids])
        return len(ids)


class _CappedReader:
    """Drains a pipe on a background thread, keeping only the first `cap`
    bytes, plus the last TAIL bytes so the end of a long output (e.g. a
    final traceback) can still be checked. Draining continues past the cap
    so the writer never blocks, but memory use stays bounded however much a
    program prints."""

    TAIL = 4096

    def __init__(self, stream: IO[bytes] | None, cap: int) -> None:
        """Set up the buffers and start draining `stream` on a daemon thread."""
        self.cap = cap
        self.data = bytearray()
        self.tail = bytearray()
        self.truncated = False
        self._thread = threading.Thread(target=self._drain, args=(stream,), daemon=True)
        self._thread.start()

    def _drain(self, stream: IO[bytes] | None) -> None:
        """Read `stream` to EOF, keeping the first `cap` bytes and a rolling
        tail, then close it (runs on the reader thread)."""
        if stream is None:
            return
        while chunk := stream.read1(65536):  # type: ignore[attr-defined]
            room = self.cap - len(self.data)
            self.data += chunk[:room]
            if len(chunk) > room:
                self.truncated = True
            self.tail = (self.tail + chunk)[-self.TAIL :]
        stream.close()

    def join(self) -> None:
        """Wait for the stream-draining thread to finish."""
        self._thread.join()

    def text(self) -> str:
        """Decode retained stream bytes with replacement for invalid UTF-8."""
        return self.data.decode("utf-8", errors="replace")


def classify(timed_out: bool, state: dict, oom_kills: int | None) -> Status:
    """A finished run's status from our timeout flag, Docker's final
    container state, and the cgroup's oom_kill count (None = unknown).

    Out of memory is decided by Docker's OOMKilled flag OR a positive kernel
    counter: the flag alone misses kills under load, and the counter can be
    unavailable (cgroup v1), so each covers the other's gap. A SIGKILL that
    neither explains is infrastructure: exit 137 is ambiguous (a program can
    also sys.exit(137)), so it is never counted against the program.
    """
    exit_code = state.get("ExitCode")
    if timed_out:
        return "timeout"
    if state.get("OOMKilled") or (exit_code != 0 and oom_kills is not None and oom_kills > 0):
        return "oom"
    if state.get("Error"):
        return "infra_error"  # the container never ran the command
    if exit_code == SIGKILL_EXIT:
        return "infra_error"
    return "ok" if exit_code == 0 else "nonzero_exit"


def _oom_kills(status: bytes | None) -> int | None:
    """oom_kill count from the wrapper's status file ("<exit> <count>").
    None (unknown) when the file is missing (e.g. after a timeout kill), the
    wrapper wrote "-" (counter unavailable), or the content is garbled; never
    an exception."""
    try:
        return int(status.split()[1]) if status else None
    except (IndexError, ValueError):
        return None


def _container_user() -> str:
    """The host user's uid:gid, so files written to /out belong to the host
    user (a uid only means something to the kernel; inside the container it
    is just an unprivileged user). Never root: fall back to nobody."""
    uid, gid = os.getuid(), os.getgid()
    return NOBODY if uid == 0 else f"{uid}:{gid}"


def _docker(
    args: Sequence[str], timeout: float = _DOCKER_CMD_TIMEOUT
) -> subprocess.CompletedProcess:
    """Run a docker CLI command; a missing CLI or a hang becomes a failed
    result (returncode 127), not an exception."""
    try:
        return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(["docker", *args], 127, "", str(exc))


def _infra(cause: str, detail: str, start: float, command: list[str]) -> RunResult:
    """An infra_error RunResult with no output, its cause code and detail, and
    the wall time since `start`."""
    return RunResult(
        status="infra_error",
        exit_code=None,
        stdout="",
        stderr="",
        stdout_truncated=False,
        stderr_truncated=False,
        out_files={},
        wall_s=time.monotonic() - start,
        detail=detail,
        infra_cause=cause,
        command=tuple(command),
    )


def _write_files(root: Path, files: Mapping[str, bytes]) -> None:
    """Write files under root. Paths come from our own registry and parser,
    so an unsafe one is a bug in the caller: raise instead of returning a
    result."""
    root.mkdir(mode=0o755)
    for name, data in files.items():
        p = PurePosixPath(name)
        if not name or p.is_absolute() or ".." in p.parts or "\\" in name or str(p) != name:
            raise ValueError(f"unsafe path for the sandbox: {name!r}")
        target = root / p
        for parent in reversed(target.relative_to(root).parents[:-1]):
            (root / parent).mkdir(mode=0o755, exist_ok=True)
        target.write_bytes(data)
        os.chmod(target, 0o644)


def _read_tree(root: Path) -> dict[str, bytes]:
    """Regular files under root. Symlinks are skipped and never followed: a
    program could otherwise point one at a host file and have us read it."""
    found = {}
    for directory, _, names in os.walk(root, followlinks=False):
        for name in names:
            p = Path(directory) / name
            if p.is_file() and not p.is_symlink():
                found[p.relative_to(root).as_posix()] = p.read_bytes()
    return dict(sorted(found.items()))
