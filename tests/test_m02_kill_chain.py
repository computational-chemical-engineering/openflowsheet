"""M02 WO-3, gate G3 (design note §2.3, ADR 0033 D2): the launcher and the three-layer kill chain,
on every platform, with the synthetic child (`tests/support/synthetic_child.py`).

Every time bound is measured here on the monotonic clock, which is system-wide, so a child's own
exit marker (`exit-<code>.json`) and this process's clock compare directly:

- (a) a cooperative cancel (the real `interruptible` check, through `INTERRUPT_CHECK`) while the
  child sleeps 60 s: the child is reaped ≤ 3.0 s after the cancel is set, also when it ignores
  SIGTERM; the interrupt propagates after the reap and the progress says `interrupt`;
- (b) `timeout_s = 1` on a 60 s child: `timed_out` ≤ 3.5 s after spawn (SIGTERM);
- (c) a child ignoring SIGTERM is reaped between the 2 s grace and 2.5 s after the TERM
  (SIGKILL), measured from the launcher's last clock read before the TERM;
- (d) the executor's forced kill (`grace_s = 0.5`, a worker that ignores the cooperative check by
  the `OPENFLOWSHEET_TEST_CHILD` hook): the worker and its child are gone ≤ 1.0 s after the kill;
- (e) the worker SIGKILLed alone by pid: the child exits 70 ≤ 2.0 s later (its lifeline);
- (f) the self-deadline, `deadline_s = 1` with a 1 s margin, lifeline held: exit 71 between 1.95
  and 2.5 s after the child has set its deadline (`docs/derivations/POST080-rulings.md`, section 1,
  Proposed);
- (g) `abort` → `crashed` with the signal recorded (the retry is the runner's, WO-4);
- (h) after the module, no synthetic child of this checkout is alive.

On Windows (ADR 0033 Amendment 1) a child is ended by its job, at once and with exit code 137,
where (a) to (c) name a signal, and (e)'s child ends with the worker's job. Gates K1 to K5 of
`docs/design/X07b-c1-windows.md` section 5 are: K1 `test_k1_*`; K2 (b) and `test_k2_*`; K3 (d) and
(e); K4 `test_k4_*`; K5 (h), and this module green three times in a row. With `RECORD_VARIABLE` in
the environment the measured numbers are written to that file.

Besides: the exit mapping of every other path (`bad_json`, `wrong_hash`, an exit code, an
environment mismatch, a spawn the OS refuses, an absent environment, an unregistered Windows), the
scrubbed environment, the request line's refusal of a non-finite number, and the protocol's
literals in the child equal to `adapters/external/protocol.py`.
"""

from __future__ import annotations

import ast
import json
import os
import platform
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT
from m02_child_support import KILL, SYNTHETIC, child_venv, ended, synthetic_children
from t07_corpus import CORPUS
from t07_jobs_support import commit
from t07_process_support import set_executor, solve_request, wait_ended, wait_until

from openflowsheet._platform import ChildJob, child_job, cpu_features
from openflowsheet.adapters.external import child_process, launcher, protocol
from openflowsheet.adapters.external.launcher import (
    ChildProgram,
    LaunchProgress,
    LaunchResult,
    Limits,
    launch,
)
from openflowsheet.application.jobs.executor import ProcessExecutor
from openflowsheet.application.jobs.interrupt import JobInterrupted, interruptible
from openflowsheet.application.jobs.worker import (
    CHILD_ATTEMPT_DIR,
    CHILD_PID_FILE,
    CHILD_VARIABLE,
)
from openflowsheet.application.local import LocalApplication
from openflowsheet.canonical import file_sha256
from openflowsheet.models.c1 import NU

WINDOWS = sys.platform == "win32"
RUNNER = file_sha256(SYNTHETIC)
TUBE = {
    "flow": 0.007146961299302104,
    "composition": [0.6975, 0.2325, 0.03, 0.017142857142857144, 0.022857142857142857],
    "temperature": 673.15,
    "outlet_pressure": 1.0e7,
    "coolant_flow": 0.007146961299302104,
    "coolant_composition": [0.0, 1.0, 0.0, 0.0, 0.0],
    "coolant_temperature": 673.15,
    "coolant_outlet_pressure": 1.0e5,
}
#: Measured bounds (§10.1 G3), seconds.
#: (c) and (f) are POST080 ruling 1. Both expect 2.0 s by arithmetic on registered constants (the
#: TERM-to-KILL grace; the deadline plus the margin), and neither time holds the host's start-up.
#: 0.5 s above is twenty times the largest excess measured and half the smallest fault worth seeing
#: (1 s). (c) sees a second or longer grace or 0.5 s added between the TERM and the reap; K1 shows
#: it. (f) sees a deadline or margin counted twice (K2) or a dropped margin (below LOW_F, which
#: leaves three ticks of a 15.6 ms timer). On Windows (c) has no TERM and no grace.
BOUND_A, BOUND_B, BOUND_C, BOUND_D, BOUND_E, BOUND_F = 3.0, 3.5, 2.5, 1.0, 2.0, 2.5
BOUND_C_WINDOWS = 1.5
LOW_F = 1.95
#: G3 (c), and K2's second launch for a child that had not said its pid within the gate's 1.0 s.
SLOW_START_TIMEOUT_S = 5.0
GRACE_S = 0.5
#: K1, K3 and K4 (design note section 5), seconds; K2's bound is `BOUND_B`.
BOUND_K1, BOUND_K4 = 30.0, 2.0
K1_ATTEMPTS = 20
MEASURED: dict[str, float] = {}
RECORD_VARIABLE = "OFS_KILL_CHAIN_RECORD"
#: What a system or its interpreter adds to a child's environment by itself.
ADDED_BY_THE_SYSTEM = {
    "win32": {"__PYVENV_LAUNCHER__"},
    "darwin": {"LC_CTYPE", "__CF_USER_TEXT_ENCODING"},
}


@pytest.fixture(scope="module", autouse=True)
def no_child_survives() -> Iterator[None]:
    """(h): after the module, no process runs this checkout's synthetic child."""
    yield
    deadline = time.monotonic() + 5.0
    while True:
        alive = synthetic_children()
        if not alive or time.monotonic() > deadline:
            break
        time.sleep(0.1)
    record = os.environ.get(RECORD_VARIABLE)
    if record:
        document = {"platform": sys.platform, "measured_s": MEASURED, "alive": alive}
        Path(record).write_text(json.dumps(document, sort_keys=True, indent=1), encoding="utf-8")
    assert alive == [], f"synthetic children survived the module: {alive}"
    print(f"\nG3 measured (s): {json.dumps(MEASURED, sort_keys=True)}")


def _program(tmp_path: Path) -> ChildProgram:
    root = tmp_path / "env"
    root.mkdir(exist_ok=True)
    return ChildProgram(Path(sys.executable), SYNTHETIC, root)


def _request(*hooks: str, deadline_s: float = 60.0, **configuration: Any) -> dict[str, Any]:
    return {
        "deadline_s": deadline_s,
        "expected": {"runner_sha256": RUNNER},
        "configuration": {"hooks": list(hooks), **configuration},
        "tube_inlet": TUBE,
    }


@pytest.fixture(scope="module")
def venv_python(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return child_venv(tmp_path_factory.mktemp("child") / "venv")


def _assert_ended_by(end: Any, posix_signal: int) -> None:
    """The launcher ended the child: with `posix_signal`, or on Windows with its job."""
    expected = (child_process.KILLED_EXIT_CODE, None) if WINDOWS else (None, posix_signal)
    assert (end.exit_code, end.signal) == expected


def _pid_in(directory: Path) -> int:
    """The interpreter's own pid, as the `pid` hook wrote it."""
    path = directory / "child.pid"
    wait_until(path.is_file, "the child's own pid", 30.0)
    return int(path.read_text())


def _exit_marker(directory: Path, code: int, patience_s: float = 10.0) -> dict[str, Any]:
    path = directory / f"exit-{code}.json"
    wait_until(path.is_file, f"the child's exit-{code} marker", patience_s)
    time.sleep(0.05)  # written before os._exit; a reader may race the write
    marker: dict[str, Any] = json.loads(path.read_text())
    return marker


class _Clock:
    """`time.monotonic` that keeps its reads: `reads[0]` is the spawn, `reads[-1]` the one after the
    reap and, after a timeout, `reads[-2]` the one that found it passed, just before the TERM."""

    def __init__(self) -> None:
        self.reads: list[float] = []

    def __call__(self) -> float:
        self.reads.append(time.monotonic())
        return self.reads[-1]


def _launch_g3c(tmp_path: Path, limits: Limits) -> tuple[LaunchResult, float]:
    """(c)'s launch, and the time from the read before the TERM to the read after the reap."""
    clock = _Clock()
    result = launch(
        _program(tmp_path),
        _request("ignore_sigterm", "sleep(60)"),
        tmp_path / "c",
        limits,
        clock=clock,
    )
    assert result.status == "timed_out"
    _assert_ended_by(result, KILL)
    return result, clock.reads[-1] - clock.reads[-2]


def _assert_g3c(term_to_reap_s: float) -> None:
    low, high = (0.0, BOUND_C_WINDOWS) if WINDOWS else (protocol.KILL_GRACE_S, BOUND_C)
    assert low <= term_to_reap_s <= high, term_to_reap_s


def _launch_g3f(tmp_path: Path, margin: str) -> tuple[LaunchResult, float, float]:
    """(f)'s launch with the child's margin set to `margin`: the result, the child's time from
    setting its deadline to its exit, and from the spawn to setting it."""
    attempt = tmp_path / "f"
    clock = _Clock()
    result = launch(
        _program(tmp_path),
        _request("sleep(60)", deadline_s=1.0),
        attempt,
        Limits(timeout_s=30.0),
        test_environment={protocol.DEADLINE_MARGIN_VARIABLE: margin},
        clock=clock,
    )
    assert (result.status, result.exit_code) == ("protocol_error", 71)
    assert "self_deadline" in result.message
    marker = _exit_marker(attempt, 71)
    assert marker["code"] == 71
    return result, marker["monotonic"] - marker["armed"], marker["armed"] - clock.reads[0]


def _assert_g3f(armed_to_exit_s: float) -> None:
    assert LOW_F <= armed_to_exit_s <= BOUND_F, armed_to_exit_s


# -- the protocol and the happy path --------------------------------------------------------------


def _literals(path: Path) -> dict[str, Any]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: dict[str, Any] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign | ast.AnnAssign):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(target, ast.Name) and node.value is not None:
                try:
                    found[target.id] = ast.literal_eval(node.value)
                except ValueError:
                    continue
    return found


def test_the_childs_protocol_literals_are_the_protocols() -> None:
    names = (
        "PROTOCOL_VERSION",
        "EXIT_LIFELINE_LOST",
        "EXIT_SELF_DEADLINE",
        "EXIT_ENVIRONMENT_MISMATCH",
        "RESULT_FILE",
        "RESULT_TEMPORARY",
        "HANDSHAKE_ARGUMENT",
        "OUTCOME_OUTLET",
        "OUTCOME_NOT_ACCEPTED",
        "OUTCOME_HANDSHAKE",
        "SELF_DEADLINE_MARGIN_S",
        "DEADLINE_MARGIN_VARIABLE",
    )
    child = _literals(SYNTHETIC)
    for name in names:
        assert child[name] == getattr(protocol, name), name


def test_an_attempt_completes_with_the_standin_closed_form(tmp_path: Path) -> None:
    attempt = tmp_path / "attempt"
    result = launch(_program(tmp_path), _request("ok"), attempt, Limits(timeout_s=30.0))
    assert result.status == "completed" and result.exit_code == 0 and result.signal is None
    assert result.document is not None and result.document["outcome"] == "outlet"
    feed = [TUBE["flow"] * y for y in TUBE["composition"]]  # type: ignore[attr-defined]
    xi = 0.25 * feed[1]
    assert result.document["tube_outlet"]["flows"] == [feed[i] + NU[i] * xi for i in range(5)]
    assert result.document["tube_outlet"]["temperature"] == TUBE["temperature"]
    assert result.logs is not None
    assert result.logs["stdout_sha256"] == file_sha256(attempt / protocol.STDOUT_FILE)
    assert result.logs["relpaths"] == {"stdout": "child.stdout", "stderr": "child.stderr"}
    assert set(result.timing) == {"startup_s", "solve_s"}
    assert result.pid is not None and ended(result.pid)
    assert not (attempt / protocol.RESULT_TEMPORARY).exists()


def test_the_handshake_reports_the_scrubbed_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NUMBA_DISABLE_JIT", "1")
    monkeypatch.setenv("PYTHONPATH", str(REPO_ROOT / "src"))
    monkeypatch.setenv("OMP_NUM_THREADS", "8")
    program = _program(tmp_path)
    result = launch(program, _request(), tmp_path / "a", Limits(timeout_s=30.0), handshake=True)
    assert result.status == "completed" and result.document is not None
    fingerprint = result.document["fingerprint"]
    allowlist = fingerprint["env_allowlist"]
    expected = {
        "HOME": "${ATTEMPT_DIR}",
        "LANG": "C.UTF-8",
        "MKL_NUM_THREADS": "1",
        "NUMBA_CACHE_DIR": str(program.environment_root / "numba-cache"),
        "NUMBA_NUM_THREADS": "1",
        "OFS_PROTOCOL": "1",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "PATH": "/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "TMPDIR": "${ATTEMPT_DIR}",
    }
    if sys.platform != "linux":
        features = cpu_features()
        assert features
        expected["OFS_CPU_FEATURES"] = features
    if WINDOWS:
        root = os.environ["SystemRoot"]
        copied = ("SystemDrive", "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER")
        expected |= {name.upper(): os.environ[name] for name in copied}
        expected |= dict.fromkeys(("TEMP", "TMP", "USERPROFILE"), "${ATTEMPT_DIR}")
        expected |= {"SYSTEMROOT": root, "PATH": rf"{root}\System32;{root}"}
        expected["OFS_BOOTSTRAP_SHA256"] = file_sha256(child_process.WINDOWS_BOOTSTRAP)
    added = {name: value for name, value in allowlist.items() if name not in expected}
    assert set(added) <= ADDED_BY_THE_SYSTEM.get(sys.platform, set()), added
    assert {name: allowlist.get(name) for name in expected} == expected
    assert set(fingerprint["thread_env"].values()) == {"1"}
    assert fingerprint["runner_sha256"] == RUNNER


def test_e32_a_relative_attempt_directory_is_the_absolute_ones_fingerprint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """M04 E32: the launcher resolves the attempt directory, so a relative one (the child's cwd
    is that directory) and a symlinked one hand the child the `HOME`/`TMPDIR` it substitutes."""
    program = _program(tmp_path)
    (tmp_path / "link").symlink_to(tmp_path, target_is_directory=True)
    monkeypatch.chdir(tmp_path)
    fingerprints = []
    for attempt in (tmp_path / "abs", Path("rel"), tmp_path / "link" / "sym"):
        result = launch(program, _request(), attempt, Limits(timeout_s=30.0), handshake=True)
        assert result.status == "completed" and result.document is not None
        fingerprints.append(result.document["fingerprint"])
    assert fingerprints[0]["env_allowlist"]["HOME"] == "${ATTEMPT_DIR}"
    assert fingerprints[0]["env_allowlist"]["TMPDIR"] == "${ATTEMPT_DIR}"
    assert fingerprints[1] == fingerprints[0] and fingerprints[2] == fingerprints[0]


def test_every_other_exit_maps_as_registered(tmp_path: Path) -> None:
    program = _program(tmp_path)
    limits = Limits(timeout_s=30.0)
    cases = {
        "bad_json": ("protocol_error", "not JSON"),
        "wrong_hash": ("protocol_error", "answers another request"),
        "exit(3)": ("crashed", "exit code 3"),
        "exit(70)": ("protocol_error", "lifeline_lost"),
        "exit(71)": ("protocol_error", "self_deadline"),
        "exit(0)": ("protocol_error", "exit 0 without result.json"),
    }
    for hook, (status, fragment) in cases.items():
        result = launch(program, _request(hook), tmp_path / hook, limits)
        assert result.status == status and fragment in result.message, (hook, result)
        assert result.document is None
    mismatched = {**_request(), "expected": {"runner_sha256": "0" * 64}}
    result = launch(program, mismatched, tmp_path / "mismatch", limits)
    assert (result.status, result.exit_code) == ("environment_mismatch", 72)
    assert result.message.startswith("environment_mismatch: runner_sha256 ")


def test_refusals_before_any_spawn(tmp_path: Path) -> None:
    program = _program(tmp_path)
    limits = Limits(timeout_s=30.0)
    missing = ChildProgram(tmp_path / "no-python", SYNTHETIC, program.environment_root)
    result = launch(missing, _request(), tmp_path / "spawn", limits)
    assert result.status == "spawn_failed" and result.pid is None
    absent = ChildProgram(program.python, SYNTHETIC, tmp_path / "no-environment")
    result = launch(absent, _request(), tmp_path / "absent", limits)
    assert result.status == "environment_unavailable" and "no environment" in result.message
    with pytest.raises(ValueError, match="canonical"):
        launch(program, {**_request(), "deadline_s": float("nan")}, tmp_path / "nan", limits)


@pytest.mark.parametrize(
    ("system", "machine", "name", "refused"),
    [
        ("win32", "ARM64", "Windows", True),
        ("win32", "AMD64", "Windows", False),
        ("darwin", "x86_64", "Darwin", False),  # unregistered: best effort
    ],
)
def test_only_an_unregistered_windows_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    system: str,
    machine: str,
    name: str,
    refused: bool,
) -> None:
    """ADR 0033 Amendment 1, D2 (c), on a planted platform. The environment is absent, which is
    looked at after the platform: its message says that the platform was let through."""
    monkeypatch.setattr(sys, "platform", system)
    monkeypatch.setattr(platform, "machine", lambda: machine)
    monkeypatch.setattr(platform, "system", lambda: name)
    program = ChildProgram(Path(sys.executable), SYNTHETIC, tmp_path / "no-environment")
    result = launch(program, _request(), tmp_path / "attempt", Limits(30.0))
    assert (result.status, result.pid) == ("environment_unavailable", None)
    assert result.message.startswith(launcher.UNSUPPORTED_PLATFORM) is refused
    assert ("no environment at" in result.message) is not refused
    assert (machine in result.message) is refused


# -- (a)-(c), (f), (g): layer L1 and the self-deadline ---------------------------------------------


@pytest.mark.parametrize("hooks", [("sleep(60)",), ("ignore_sigterm", "sleep(60)")])
def test_g3a_a_cooperative_cancel_reaps_the_child_and_propagates(
    tmp_path: Path, hooks: tuple[str, ...]
) -> None:
    cancel = threading.Event()
    set_at: list[float] = []
    progress = LaunchProgress()

    def cancel_soon(pid: int) -> None:
        def fire() -> None:
            set_at.append(time.monotonic())
            cancel.set()

        threading.Timer(1.1, fire).start()  # mid-poll: the worst phase

    with interruptible(cancel, None), pytest.raises(JobInterrupted) as raised:
        launch(
            _program(tmp_path),
            _request(*hooks),
            tmp_path / "a",
            Limits(timeout_s=60.0),
            progress=progress,
            on_spawn=cancel_soon,
        )
    elapsed = time.monotonic() - set_at[0]
    assert raised.value.reason == "cancel_requested"
    assert progress.pid is not None and ended(progress.pid)
    assert progress.terminated == "interrupt"
    _assert_ended_by(progress, KILL if "ignore_sigterm" in hooks else signal.SIGTERM)
    assert elapsed <= BOUND_A, elapsed
    MEASURED[f"a_{'kill' if 'ignore_sigterm' in hooks else 'term'}"] = round(elapsed, 3)


def test_g3b_a_timeout_ends_the_attempt_timed_out(tmp_path: Path) -> None:
    result = launch(_program(tmp_path), _request("sleep(60)"), tmp_path / "b", Limits(1.0))
    assert result.status == "timed_out"
    _assert_ended_by(result, signal.SIGTERM)
    assert result.wall_s is not None and 1.0 <= result.wall_s <= BOUND_B, result.wall_s
    MEASURED["b_timed_out_after_spawn"] = round(result.wall_s, 3)


def test_g3c_a_child_ignoring_sigterm_is_killed_after_the_grace(
    tmp_path: Path, record_property: Callable[[str, object], None]
) -> None:
    # The child must have set SIGTERM to be ignored before the TERM comes: a slow start gets time.
    _, term_to_reap = _launch_g3c(tmp_path, Limits(SLOW_START_TIMEOUT_S))
    record_property("g3c_term_to_reap_s", term_to_reap)
    _assert_g3c(term_to_reap)
    MEASURED["c_after_term_upper"] = round(term_to_reap, 3)


@pytest.mark.skipif(WINDOWS, reason="Windows has no TERM and no grace")
def test_g3c_control_a_longer_grace_misses_the_bound(tmp_path: Path) -> None:
    """K1: a grace of 3 s fails (c)'s comparison, and would have passed the 3.5 s it replaces."""
    limits = Limits(SLOW_START_TIMEOUT_S, kill_grace_s=3.0)
    _, term_to_reap = _launch_g3c(tmp_path, limits)
    with pytest.raises(AssertionError):
        _assert_g3c(term_to_reap)
    assert term_to_reap < 3.5, term_to_reap


def test_g3f_the_self_deadline_exits_71(
    tmp_path: Path, record_property: Callable[[str, object], None]
) -> None:
    result, armed_to_exit, spawn_to_armed = _launch_g3f(tmp_path, "1")
    record_property("g3f_armed_to_exit_s", armed_to_exit)
    record_property("g3f_spawn_to_armed_s", spawn_to_armed)
    record_property("g3f_spawn_to_exit_s", result.wall_s)
    assert result.wall_s is not None
    _assert_g3f(armed_to_exit)
    # A4: the registered criterion, kept until the user accepts the amendment; then this goes.
    if sys.platform == "linux":
        assert result.wall_s <= 3.0, result.wall_s
    MEASURED["f_exit71_after_spawn"] = round(result.wall_s, 3)


def test_g3f_control_a_doubled_margin_misses_the_bound(tmp_path: Path) -> None:
    """K2: a margin of 2 s, as one counted twice, fails (f)'s comparison."""
    _, armed_to_exit, _ = _launch_g3f(tmp_path, "2")
    with pytest.raises(AssertionError):
        _assert_g3f(armed_to_exit)


def test_g3g_an_abort_is_a_crash_with_its_signal(tmp_path: Path) -> None:
    result = launch(_program(tmp_path), _request("abort"), tmp_path / "g", Limits(30.0))
    assert result.status == "crashed"
    if WINDOWS:  # the C runtime's abort: 3, or the fast-fail status
        assert result.signal is None and result.exit_code in (3, 0xC0000409), result
        return
    assert (result.signal, result.exit_code) == (signal.SIGABRT, None)
    assert result.message == f"crashed: killed by signal {int(signal.SIGABRT)}"


# -- (d), (e): layers L2 and L3 through the process executor ---------------------------------------


@pytest.fixture
def child_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[LocalApplication]:
    monkeypatch.setenv(CHILD_VARIABLE, str(SYNTHETIC))
    directory = tmp_path / "project"
    LocalApplication.create(directory).close()
    set_executor(directory, grace_s=GRACE_S)
    application = LocalApplication.open(directory, executor=ProcessExecutor(test_hooks=True))
    try:
        yield application
    finally:
        application.close()


def _running_with_child(app: LocalApplication, key: str) -> tuple[str, int, int, Path]:
    revision_id = commit(app, CORPUS["SYN-001-nominal"]())
    job = app.submit_job(solve_request(key, revision_id)).job
    assert app.store.directory is not None
    job_directory = app.store.directory / "jobs" / job.job_id
    pid_file = job_directory / CHILD_PID_FILE
    wait_until(pid_file.is_file, "the worker's child to spawn")
    time.sleep(0.05)
    worker_pid = app.executor.pid(job.job_id)  # type: ignore[union-attr]
    assert worker_pid is not None
    child_pid = int(pid_file.read_text())
    if sys.platform != "win32":
        assert os.getpgid(worker_pid) == worker_pid  # L2: the worker leads its own group
        assert os.getpgid(child_pid) == worker_pid  # the child stays in it
    return job.job_id, worker_pid, child_pid, job_directory / CHILD_ATTEMPT_DIR


def _wait_gone(pid: int, patience_s: float = 10.0) -> float:
    deadline = time.monotonic() + patience_s
    while not ended(pid):
        assert time.monotonic() < deadline, f"process {pid} is still alive"
        time.sleep(0.005)
    return time.monotonic()


def test_g3d_the_executors_forced_kill_takes_the_worker_and_its_child(
    child_app: LocalApplication,
) -> None:
    job_id, worker_pid, child_pid, _ = _running_with_child(child_app, "forced")
    before = time.monotonic()
    child_app.cancel_job(job_id)
    cancelled = time.monotonic()
    worker_gone = _wait_gone(worker_pid)
    child_gone = _wait_gone(child_pid)
    job = wait_ended(child_app, job_id)
    assert job.status == "cancelled" and job.ending is not None
    assert (job.ending.reason, job.ending.interruption) == ("cancel_requested", "forced")
    # The kill is due `grace_s` after the cancel (timed from inside `cancel_job`, at the next
    # 0.1 s supervisor poll): never before it, and both processes gone within the bound after it.
    # The lower bound counts from before the call and the upper from its return, so that the time
    # the call itself takes counts against neither.
    gone = max(worker_gone, child_gone)
    assert gone - before >= GRACE_S, gone - before
    elapsed = gone - cancelled
    assert elapsed <= GRACE_S + BOUND_D, elapsed
    MEASURED["d_both_gone_after_cancel"] = round(elapsed, 3)


def test_g3e_a_worker_killed_alone_leaves_its_child_to_its_lifeline(
    child_app: LocalApplication,
) -> None:
    job_id, worker_pid, child_pid, attempt = _running_with_child(child_app, "orphaned")
    os.kill(worker_pid, KILL)
    killed = time.monotonic()
    child_gone = _wait_gone(child_pid)
    if WINDOWS:  # the worker's job ends the child, which then writes no marker
        after_kill = child_gone - killed
    else:
        marker = _exit_marker(attempt, protocol.EXIT_LIFELINE_LOST)
        assert marker["code"] == 70
        after_kill = marker["monotonic"] - killed
    assert 0.0 <= after_kill <= BOUND_E, after_kill
    job = wait_ended(child_app, job_id)
    assert job.ending is not None and job.ending.reason == "worker_lost"
    MEASURED["e_child_gone_after_worker_kill"] = round(after_kill, 3)


# -- K1, K2, K4 (ADR 0033 Amendment 1): a child started from a venv, as the reactor's is ---------


def test_k1_numpy_imports_while_the_lifeline_reads(tmp_path: Path, venv_python: Path) -> None:
    program = ChildProgram(venv_python, SYNTHETIC, tmp_path)
    request = _request("sleep(0.2)", "import(numpy)")  # the thread is in its read by then
    slowest = 0.0
    for number in range(K1_ATTEMPTS):
        attempt = tmp_path / str(number)
        result = launch(program, request, attempt, Limits(BOUND_K1))
        stderr = (attempt / protocol.STDERR_FILE).read_text(errors="replace")
        assert result.status == "completed", (number, result.status, result.message, stderr)
        assert result.wall_s is not None
        slowest = max(slowest, result.wall_s)
        MEASURED["k1_answered"], MEASURED["k1_slowest"] = number + 1, round(slowest, 3)
    assert slowest <= BOUND_K1


def test_k2_a_timeout_ends_the_venvs_interpreter_too(tmp_path: Path, venv_python: Path) -> None:
    program = ChildProgram(venv_python, SYNTHETIC, tmp_path)

    def timed_out(attempt: Path, timeout_s: float) -> float:
        result = launch(program, _request("pid", "sleep(60)"), attempt, Limits(timeout_s))
        assert result.status == "timed_out"
        _assert_ended_by(result, signal.SIGTERM)
        assert result.wall_s is not None
        assert timeout_s <= result.wall_s <= timeout_s + BOUND_B - 1.0, result.wall_s
        return result.wall_s

    attempt, limit = tmp_path / "a", 1.0
    wall_s = timed_out(attempt, limit)  # K2's criterion
    MEASURED["k2_wall"] = round(wall_s, 3)
    if not (attempt / "child.pid").is_file():  # it had not started yet: nothing to look for
        attempt, limit = tmp_path / "slow", SLOW_START_TIMEOUT_S
        wall_s = timed_out(attempt, limit)
    returned = time.monotonic()
    late = _wait_gone(_pid_in(attempt)) - returned
    MEASURED["k2_interpreter_gone_after_return"] = round(late, 3)
    assert wall_s + late <= limit + BOUND_B - 1.0


def test_k4_a_killed_launcher_outside_a_worker_takes_its_child(
    tmp_path: Path, venv_python: Path
) -> None:
    attempt, note = tmp_path / "a", tmp_path / "launcher.json"
    script = SYNTHETIC.with_name("bare_launcher.py")
    outer = subprocess.Popen(
        [sys.executable, str(script), str(venv_python), str(tmp_path), str(attempt)],
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")},
    )
    try:
        wait_until(note.is_file, "the launcher to spawn its child", 60.0)
        pids = json.loads(note.read_text())
        interpreter = _pid_in(attempt)
        assert not ended(pids["child"]) and not ended(interpreter)
        os.kill(pids["launcher"], KILL)
        killed = time.monotonic()
        elapsed = max(_wait_gone(pids["child"]), _wait_gone(interpreter)) - killed
    finally:
        outer.kill()
        outer.wait()
    MEASURED["k4_both_gone_after_launcher_kill"] = round(elapsed, 3)
    MEASURED["k4_processes"] = len({pids["child"], interpreter})
    assert elapsed <= BOUND_K4, elapsed


def test_k4_without_a_job_the_lifeline_ends_the_child(tmp_path: Path, venv_python: Path) -> None:
    program = ChildProgram(venv_python, SYNTHETIC, tmp_path)
    process = _bare_child(program, tmp_path, launcher.child_command(program, False))
    interpreter = _pid_in(tmp_path)
    assert process.stdin is not None
    process.stdin.close()
    closed = time.monotonic()
    assert process.wait(10.0) == protocol.EXIT_LIFELINE_LOST
    elapsed = max(time.monotonic(), _wait_gone(interpreter)) - closed
    MEASURED["k4_exit70_after_close"] = round(elapsed, 3)
    assert elapsed <= BOUND_K4, elapsed


def _bare_child(program: ChildProgram, cwd: Path, command: list[str]) -> subprocess.Popen[bytes]:
    """The child as `launch` starts it, sleeping, but with nobody that would end it."""
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        cwd=cwd.resolve(),
        env=launcher.scrubbed_environment(cwd.resolve(), program.environment_root),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    assert process.stdin is not None
    process.stdin.write(launcher.request_line(_request("pid", "sleep(60)"))[0])
    process.stdin.flush()
    return process


# -- the Windows path of the launcher, judged off Windows -----------------------------------------

POSIX_ONLY = pytest.mark.skipif(WINDOWS, reason="the tests above run the Windows path itself")


class _FakeJob:
    """`_platform.ChildJob` with a POSIX kill, and what was asked of it."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.calls: list[Any] = []

    def terminate(self, exit_code: int) -> None:
        self.calls.append(("terminate", exit_code))
        os.kill(self.pid, KILL)

    def close(self) -> None:
        self.calls.append("close")


@pytest.fixture
def windows_launcher(monkeypatch: pytest.MonkeyPatch) -> list[_FakeJob]:
    jobs: list[_FakeJob] = []

    def fake(pid: int) -> _FakeJob:
        jobs.append(_FakeJob(pid))
        return jobs[-1]

    for module in (launcher, child_process):
        monkeypatch.setattr(module, "is_windows", lambda: True)
    monkeypatch.setattr(launcher, "platform_id", lambda: "windows-x86_64")
    monkeypatch.setattr(child_process, "child_job", fake)
    return jobs


@POSIX_ONLY
def test_the_bootstrap_runs_the_child_unchanged(
    tmp_path: Path, windows_launcher: list[_FakeJob]
) -> None:
    program = _program(tmp_path)
    prefix = [str(program.python), "-I", "-B", "-X", "utf8", str(child_process.WINDOWS_BOOTSTRAP)]
    assert launcher.child_command(program, True) == [*prefix, str(SYNTHETIC), "--handshake"]
    result = launch(program, _request(), tmp_path / "h", Limits(30.0), handshake=True)
    assert result.status == "completed" and result.document is not None
    fingerprint = result.document["fingerprint"]
    assert fingerprint["runner_sha256"] == RUNNER
    bootstrap = fingerprint["env_allowlist"]["OFS_BOOTSTRAP_SHA256"]
    assert bootstrap == file_sha256(child_process.WINDOWS_BOOTSTRAP)
    assert fingerprint["env_allowlist"]["USERPROFILE"] == "${ATTEMPT_DIR}"
    result = launch(program, _request("import(numpy)"), tmp_path / "e", Limits(30.0))
    assert result.status == "completed", result
    assert [job.calls for job in windows_launcher] == [["close"], ["close"]]


@POSIX_ONLY
def test_the_bootstraps_lifeline_exits_70(tmp_path: Path, windows_launcher: list[Any]) -> None:
    program = _program(tmp_path)
    process = _bare_child(program, tmp_path, launcher.child_command(program, False))
    _pid_in(tmp_path)
    assert process.stdin is not None
    process.stdin.close()
    assert process.wait(BOUND_E) == protocol.EXIT_LIFELINE_LOST


@POSIX_ONLY
def test_a_timeout_ends_the_job_without_a_grace(
    tmp_path: Path, windows_launcher: list[_FakeJob]
) -> None:
    hooks = _request("ignore_sigterm", "sleep(60)")
    result = launch(_program(tmp_path), hooks, tmp_path / "a", Limits(1.0))
    assert result.status == "timed_out" and result.wall_s is not None and result.wall_s < 2.0
    assert windows_launcher[0].calls == [("terminate", child_process.KILLED_EXIT_CODE), "close"]


def test_a_child_without_its_job_is_killed_unless_it_has_ended(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pids: list[int] = []

    def refuse(pid: int) -> None:
        pids.append(pid)
        raise OSError("access denied")

    monkeypatch.setattr(child_process, "child_job", refuse)
    result = launch(_program(tmp_path), _request("sleep(60)"), tmp_path / "a", Limits(30.0))
    assert result.status == "spawn_failed" and "access denied" in result.message
    assert ended(pids[0])

    def refuse_late(pid: int) -> ChildJob:
        wait_until(lambda: ended(pid), "the child to end by itself", 30.0)
        job = child_job(pid)  # Windows refuses here by itself; POSIX has no job to give
        if job is None:
            raise OSError("access denied")
        return job

    monkeypatch.setattr(child_process, "child_job", refuse_late)
    script = tmp_path / "ends.py"
    script.write_text("raise SystemExit(1)\n", encoding="utf-8")
    ends = ChildProgram(Path(sys.executable), script, tmp_path / "env")
    result = launch(ends, _request(), tmp_path / "b", Limits(30.0))
    assert (result.status, result.exit_code) == ("crashed", 1)


def test_a_native_crash_is_also_written_in_hexadecimal(tmp_path: Path) -> None:
    status, message = launcher._exit_failure(0xC0000005, 0xC0000005, None, tmp_path / "none")
    assert (status, message) == ("crashed", "crashed: exit code 3221225477 (0xC0000005)")
