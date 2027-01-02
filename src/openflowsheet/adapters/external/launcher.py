"""The launcher: one external attempt as one child process, and the kill chain's adapter-owned
layer (M02 design note §2.3, ADR 0033 D1, D2).

`launch` runs one child — an interpreter in isolated mode (`-I`) on one script — in a private
working directory (the attempt directory), with a scrubbed environment (an allowlist, never
inheritance), its stdout and stderr in files (never pipes, so no pipe-buffer deadlock), and the
request as one JSON line on stdin. **Stdin stays open for the whole attempt: it is the child's
lifeline** (layer L3); the child exits on its end of file and at its own deadline.

**Layer L1 (this module).** The launcher polls the child every `POLL_S` (0.2 s); between polls it
calls the job's cooperative check (the `INTERRUPT_CHECK` installed by `application.jobs.interrupt`,
ADR 0020 D3) and then its own per-attempt deadline. On a timeout or an interrupt it sends SIGTERM,
waits `kill_grace_s` (2.0 s), sends SIGKILL, and reaps. A timeout is returned as `timed_out`; an
interrupt propagates after the child is reaped (the caller records the attempt `cancelled` on its
way out). Layer L2 — the executor's forced kill of the worker's whole process group — needs the
child to stay in the worker's group, so the child is never given a session of its own.

**Exit mapping (§2.3 step 9).** Exit 0 with a valid `result.json` whose `request_sha256` is the
request's → `completed` with the document; exit 0 otherwise → `protocol_error`; 70 and 71 (the
child's lifeline and self-deadline, seen only if this launcher survived them) → `protocol_error`;
72 → `environment_mismatch` with the child's one line of reason; a signal or any other code →
`crashed`. A spawn the operating system refuses → `spawn_failed`; an absent environment root or an
unregistered Windows → `environment_unavailable`, without a spawn.

**On Windows (ADR 0033 Amendment 1)** the child runs unchanged under the bootstrap
`windows_child.py`, in a kill-on-close Job Object of the attempt (`_platform.child_job`) nested in
the worker's. A timeout or an interrupt ends that job at once, with exit code 137:
there is no SIGTERM, so no grace step, and no signal in the record.

**Isolation profile `external-subprocess-v1`.** It provides a separate interpreter and address
space, an environment allowlist, a private working directory, one thread, a wall-clock limit with
TERM→KILL escalation, termination on cooperative cancel, on a forced kill of the worker and on the
worker's death, output read from one validated file. It provides **no** filesystem confinement,
network isolation, memory or CPU quota, or syscall filtering: **it is not a sandbox**, and trust
rests on the provenance of the pinned code. It is registered on the platforms in
`REGISTERED_PLATFORM_IDS`. Another Linux or macOS is best effort (the same mechanisms); another
Windows is refused before spawn.

**Repeatability** is promised on one machine only: two machines of one platform may differ in an
answer's last digits (measured on two Windows runners, `docs/X07b_DECISIONS.md`, X07B-9b).
"""

from __future__ import annotations

import json
import math
import platform
import subprocess
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Literal

from openflowsheet._platform import cpu_features, is_windows, platform_id
from openflowsheet.adapters.external.child_process import (
    WINDOWS_BOOTSTRAP,
    ChildProcess,
    windows_variables,
)
from openflowsheet.adapters.external.protocol import (
    EXIT_ENVIRONMENT_MISMATCH,
    EXIT_LIFELINE_LOST,
    EXIT_OK,
    EXIT_SELF_DEADLINE,
    HANDSHAKE_ARGUMENT,
    KILL_GRACE_S,
    OUTCOME_HANDSHAKE,
    OUTCOME_NOT_ACCEPTED,
    OUTCOME_OUTLET,
    POLL_S,
    PROTOCOL_VERSION,
    RESULT_FILE,
    STDERR_FILE,
    STDOUT_FILE,
)
from openflowsheet.canonical import document_sha256, file_sha256, first_noncanonical
from openflowsheet.numerics.solve_record import INTERRUPT_CHECK

__all__ = [
    "ChildProgram",
    "LaunchProgress",
    "LaunchResult",
    "LaunchStatus",
    "Limits",
    "REGISTERED_PLATFORM_IDS",
    "UNSUPPORTED_PLATFORM",
    "child_command",
    "crash_text",
    "exit_status",
    "launch",
    "platform_refusal",
    "scrubbed_environment",
]

LaunchStatus = Literal[
    "completed",
    "timed_out",
    "crashed",
    "protocol_error",
    "spawn_failed",
    "environment_unavailable",
    "environment_mismatch",
]
#: Where `external-subprocess-v1` is registered: gates K1 to K5 of `docs/design/X07b-c1-windows.md`
#: passed there (ADR 0033 Amendment 1, D2 (c)).
REGISTERED_PLATFORM_IDS: Final = frozenset(
    {"linux-x86_64", "linux-aarch64", "macos-arm64", "windows-x86_64"}
)
#: §2.3: the message of a refusal on a platform the profile does not register.
UNSUPPORTED_PLATFORM: Final = "external_execution_unsupported_platform"
#: Windows: the least exit code that is an NTSTATUS error (a native crash), which is documented,
#: and so also written, in hexadecimal.
_NTSTATUS_ERROR: Final = 0xC0000000
#: The child's own message on stderr is carried at most this long into the attempt record.
_MESSAGE_LIMIT: Final = 1024


@dataclass(frozen=True)
class ChildProgram:
    """What an attempt runs: an interpreter, a script, and the environment root its caches live
    under (`NUMBA_CACHE_DIR = <root>/numba-cache`). An absent root is `environment_unavailable`."""

    python: Path
    script: Path
    environment_root: Path


@dataclass(frozen=True)
class Limits:
    """One attempt's wall-clock limit and the TERM→KILL grace (the variant's `execution`)."""

    timeout_s: float
    kill_grace_s: float = KILL_GRACE_S

    def __post_init__(self) -> None:
        for name in ("timeout_s", "kill_grace_s"):
            value = getattr(self, name)
            if not (math.isfinite(value) and value > 0.0):
                raise ValueError(f"{name} = {value!r} must be a positive finite number")


@dataclass
class LaunchProgress:
    """What is known about an attempt so far, filled in as it runs. A caller reads it after an
    interrupt propagated out of `launch`, to record the attempt it ended."""

    pid: int | None = None
    exit_code: int | None = None
    signal: int | None = None
    wall_s: float | None = None
    #: Why the launcher terminated the child, if it did: `timeout` or `interrupt`.
    terminated: str | None = None
    logs: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class LaunchResult:
    """An attempt's end: its status, the child's exit, the validated `result.json` (`completed`
    only), the logs' hashes and relative paths, and the wall time from spawn to reap."""

    status: LaunchStatus
    exit_code: int | None
    signal: int | None
    message: str
    document: Mapping[str, Any] | None = None
    logs: Mapping[str, Any] | None = None
    wall_s: float | None = None
    pid: int | None = None
    timing: Mapping[str, Any] = field(default_factory=dict)


def scrubbed_environment(
    attempt_dir: Path, environment_root: Path, extra: Mapping[str, str] | None = None
) -> dict[str, str]:
    """§2.3 step 2: the child's whole environment, an allowlist. A user's `NUMBA_*`, `OMP_*` or
    `PYTHON*` never reaches the child; `extra` is the launcher's test-only addition. Where the
    child cannot read `/proc/cpuinfo`, `OFS_CPU_FEATURES` puts the processor into its fingerprint
    (ADR 0033 Amendment 1, D4); Windows also has `windows_variables`."""
    environment = {
        "PATH": "/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "HOME": str(attempt_dir),
        "TMPDIR": str(attempt_dir),
        "PYTHONHASHSEED": "0",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "NUMBA_NUM_THREADS": "1",
        "NUMBA_CACHE_DIR": str(environment_root / "numba-cache"),
        "OFS_PROTOCOL": str(PROTOCOL_VERSION),
    }
    features = cpu_features()
    if features is not None:
        environment["OFS_CPU_FEATURES"] = features
    if is_windows():
        environment.update(windows_variables(attempt_dir))
    if extra:
        environment.update(extra)
    return environment


def child_command(program: ChildProgram, handshake: bool) -> list[str]:
    """The child's command line. On Windows its script runs under the bootstrap; `-B`, because a
    directory there is not read-only and bytecode would move the export's tree hash."""
    command = [str(program.python), "-I"]
    if is_windows():
        command += ["-B", "-X", "utf8", str(WINDOWS_BOOTSTRAP)]
    command.append(str(program.script))
    if handshake:
        command.append(HANDSHAKE_ARGUMENT)
    return command


def request_line(request: Mapping[str, Any]) -> tuple[bytes, str]:
    """The stdin line for `request` and its `request_sha256` (the `document_sha256` of the line's
    document without that member). Floats are written by `repr`, an exact round trip; a
    non-finite number is refused here, before any spawn."""
    payload = {"protocol": PROTOCOL_VERSION, **request}
    pointer = first_noncanonical(payload)
    if pointer is not None:
        raise ValueError(f"a child request must be canonical JSON; not at {pointer!r}")
    digest = document_sha256(payload)
    line = json.dumps({**payload, "request_sha256": digest}, allow_nan=False) + "\n"
    return line.encode("utf-8"), digest


def platform_refusal() -> str | None:
    """Why this platform starts no child, or `None`: a Windows whose gates have not passed."""
    if is_windows() and platform_id() not in REGISTERED_PLATFORM_IDS:
        return (
            f"{UNSUPPORTED_PLATFORM}: external-subprocess-v1 refuses Windows on "
            f"{platform.machine()}, where its gates have not passed"
        )
    return None


def _unavailable(message: str) -> LaunchResult:
    return LaunchResult("environment_unavailable", None, None, message)


def launch(
    program: ChildProgram,
    request: Mapping[str, Any],
    attempt_dir: Path,
    limits: Limits,
    *,
    handshake: bool = False,
    progress: LaunchProgress | None = None,
    on_spawn: Callable[[int], None] | None = None,
    check: Callable[[], None] | None = None,
    use_installed_check: bool = True,
    test_environment: Mapping[str, str] | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> LaunchResult:
    """Run one attempt of `program` on `request` in `attempt_dir` (created; must be private to
    the attempt) under `limits`, and return how it ended.

    `check` is the cooperative check called between polls; by default the one installed in
    `INTERRUPT_CHECK` (none outside a job). `use_installed_check=False` with no `check` disables
    it (a worker test hook that ignores cancellation, gate G3 (d)). `on_spawn` sees the child's
    pid once it runs. `test_environment` is added to the scrubbed environment; no API reaches it.
    However the spawned child's block is left, `_reap_and_record` terminates a child still running
    and records its end in `progress`, also when an interrupt propagates. A child that ended within
    its deadline other than with `EXIT_OK` ends as `_exit_failure` reads its exit.
    """
    refusal = platform_refusal()  # before spawn
    if refusal is not None:
        return _unavailable(refusal)
    if not program.environment_root.is_dir():
        return _unavailable(
            f"environment_unavailable: no environment at {program.environment_root}"
        )
    line, digest = request_line(request)
    if check is None and use_installed_check:
        check = INTERRUPT_CHECK.get()
    progress = progress if progress is not None else LaunchProgress()
    attempt_dir.mkdir(parents=True, exist_ok=True)
    # The child runs in `attempt_dir` and reads it back as `os.getcwd()`, the physical path; its
    # `HOME`/`TMPDIR` must name the same directory, or a relative path would point below itself
    # and stay literal in the fingerprint's `env_allowlist` (E31/E32: every experiment key moved).
    attempt_dir = attempt_dir.resolve()
    command = child_command(program, handshake)
    environment = scrubbed_environment(attempt_dir, program.environment_root, test_environment)
    stdout_path = attempt_dir / STDOUT_FILE
    stderr_path = attempt_dir / STDERR_FILE
    with open(stdout_path, "wb") as stdout, open(stderr_path, "wb") as stderr:
        started = clock()
        try:
            child = ChildProcess.start(
                command, environment, (stdout, stderr), attempt_dir, limits.kill_grace_s
            )
        except OSError as error:  # FileNotFoundError, PermissionError, ENOEXEC, ...
            return LaunchResult("spawn_failed", None, None, f"spawn_failed: {error}")
        process = child.process
        progress.pid = process.pid
        try:
            if on_spawn is not None:
                on_spawn(process.pid)
            child.send(line)
            timed_out = _await_exit(child, started + limits.timeout_s, check, clock, progress)
        finally:
            _reap_and_record(child, started, clock, progress)
    logs = {
        "stdout_sha256": file_sha256(stdout_path),
        "stderr_sha256": file_sha256(stderr_path),
        "relpaths": {"stdout": STDOUT_FILE, "stderr": STDERR_FILE},
    }
    progress.logs = logs
    exit_code, signal_number = progress.exit_code, progress.signal

    def ended(status: LaunchStatus, message: str, **extra: Any) -> LaunchResult:
        return LaunchResult(
            status,
            exit_code,
            signal_number,
            message,
            logs=logs,
            wall_s=progress.wall_s,
            pid=process.pid,
            **extra,
        )

    if timed_out:
        return ended("timed_out", f"timed_out: no answer within {limits.timeout_s!r} s")
    if process.returncode == EXIT_OK:
        document, problem = _read_result(attempt_dir / RESULT_FILE, digest, handshake)
        if document is None:
            return ended("protocol_error", f"protocol_error: {problem}")
        timing = document.get("timing")
        return ended(
            "completed",
            "",
            document=document,
            timing=dict(timing) if isinstance(timing, Mapping) else {},
        )
    return ended(*_exit_failure(process.returncode, exit_code, signal_number, stderr_path))


def _await_exit(
    child: ChildProcess,
    deadline: float,
    check: Callable[[], None] | None,
    clock: Callable[[], float],
    progress: LaunchProgress,
) -> bool:
    """Wait for the child, `POLL_S` at a time, calling `check` between polls; return whether it
    timed out. At `deadline` on `clock` it marks `progress.terminated` as `timeout` and terminates
    the child. An exception from `check` propagates; `launch`'s `finally` then terminates and
    reaps the child."""
    while True:
        try:
            child.process.wait(timeout=POLL_S)
            return False
        except subprocess.TimeoutExpired:
            pass
        if check is not None:
            check()  # an interrupt propagates; `launch`'s `finally` terminates and reaps the child
        if clock() >= deadline:
            progress.terminated = "timeout"
            child.terminate()
            return True


def _reap_and_record(
    child: ChildProcess,
    started: float,
    clock: Callable[[], float],
    progress: LaunchProgress,
) -> None:
    """End the attempt however `launch` leaves the block after the spawn, and record its end in
    `progress`. A child still running (an exception left the block: an interrupt from `check`,
    an error from `on_spawn`) is marked `progress.terminated` `interrupt`, unless a reason is
    already set, and terminated; then its job and its lifeline (stdin) are closed, and
    `progress.wall_s` (since `started` on `clock`), `progress.exit_code` and `progress.signal` are
    written, in that order."""
    try:
        if child.process.returncode is None:
            progress.terminated = progress.terminated or "interrupt"
            child.terminate()
    finally:
        # The lifeline is closed only once the child is reaped, so the exit status recorded
        # is the child's own answer or the launcher's signal, never the lifeline's.
        child.close()
    progress.wall_s = clock() - started
    progress.exit_code, progress.signal = exit_status(child.process.returncode)


def exit_status(returncode: int | None) -> tuple[int | None, int | None]:
    """`(exit_code, signal)`: a negative return code is a signal (POSIX `Popen`)."""
    if returncode is None:
        return None, None
    if returncode < 0:
        return None, -returncode
    return returncode, None


def _read_result(path: Path, digest: str, handshake: bool) -> tuple[dict[str, Any] | None, str]:
    """The child's `result.json`, validated as the protocol's envelope, or the reason it is not.
    The payload's own shape (an outlet, a stage, a fingerprint) is the caller's to check."""
    if not path.is_file():
        return None, f"exit 0 without {RESULT_FILE}"
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return None, f"{RESULT_FILE} is not JSON: {error}"
    if not isinstance(document, dict):
        return None, f"{RESULT_FILE} is not an object"
    if document.get("protocol") != PROTOCOL_VERSION:
        return None, f"{RESULT_FILE} protocol {document.get('protocol')!r}, not {PROTOCOL_VERSION}"
    if document.get("request_sha256") != digest:
        return None, f"{RESULT_FILE} answers another request ({document.get('request_sha256')!r})"
    expected = {OUTCOME_HANDSHAKE} if handshake else {OUTCOME_OUTLET, OUTCOME_NOT_ACCEPTED}
    if document.get("outcome") not in expected:
        return None, f"{RESULT_FILE} outcome {document.get('outcome')!r} not in {sorted(expected)}"
    if not isinstance(document.get("fingerprint"), dict):
        return None, f"{RESULT_FILE} carries no fingerprint object"
    return document, ""


def _exit_failure(
    returncode: int | None, exit_code: int | None, signal_number: int | None, stderr_path: Path
) -> tuple[LaunchStatus, str]:
    """The status and message of a child that ended within its deadline with a `returncode`
    other than `EXIT_OK`: `protocol_error` for a lost lifeline or the child's own deadline,
    `environment_mismatch` with the last line of `stderr_path`, else `crashed` by
    `signal_number` or by `exit_code`."""
    if returncode == EXIT_LIFELINE_LOST:
        return "protocol_error", "protocol_error: lifeline_lost (the child saw stdin close)"
    if returncode == EXIT_SELF_DEADLINE:
        return "protocol_error", "protocol_error: self_deadline (the child's own deadline)"
    if returncode == EXIT_ENVIRONMENT_MISMATCH:
        return "environment_mismatch", f"environment_mismatch: {_last_line(stderr_path)}"
    return "crashed", f"crashed: {crash_text(exit_code, signal_number)}"


def crash_text(exit_code: int | None, signal_number: int | None) -> str:
    """How a child ended, in words: by `signal_number`, else with `exit_code`."""
    if signal_number is not None:
        return f"killed by signal {signal_number}"
    if exit_code is not None and exit_code >= _NTSTATUS_ERROR:
        return f"exit code {exit_code} (0x{exit_code:08X})"
    return f"exit code {exit_code}"


def _last_line(path: Path) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    return lines[-1][:_MESSAGE_LIMIT] if lines else "(no reason on stderr)"
