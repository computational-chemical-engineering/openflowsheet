"""The session with an external unit's model: one child process per unit and run, which answers
questions until the run ends (X27, design note sections 4.2 and 9; ADR 0084 D1).

`ExternalSession` is the model that an `ExternalBlock` asks, a callable `(question, purpose) ->
ExternalAnswer`; the exact cache stands before it (`ExternalCalls`), so each question that arrives
is a new one. The child runs in the isolation profile `external-subprocess-v1` of `launcher.py`:
its environment, its platforms, and the kill chain of `ChildProcess`. It differs in the exchange:
the standard output is a pipe, and the messages are those of `unit_messages.py`.

**The start** is eager: the files of the package are still those of the description, the child says
`hello` with the digest of its description, and `open` gives it the ports and the settings.

**The end.** `close` asks the child to end, and ends it when it does not. Every fault ends the
child at once and is an `ExternalFault`, no refused trial, since a clock or a crash must not steer
the path of a solve: `external_timeout`, `external_crashed`, `external_answer_invalid`,
`external_call_limit`; at the start also `external_start_failed`, `external_environment_changed`
and `external_open_refused`. The first fault stays: each later question raises it again, without a
new child. On POSIX only the child itself is ended: a program that the model has started computes
on unless the model ends it, as `run` of the template's `ofs_unit.py` does; on Windows the job ends
it. A cooperative interrupt (`INTERRUPT_CHECK`) is looked for before each question and while an
answer is awaited; it ends the child and propagates.

Nothing else leaves a session: any other exception within a question is `external_crashed`, and at
the start `external_start_failed`. Past the session it would be an error of the evaluation, which
the solver takes for a refused trial. A question after the end is `external_crashed` too.
"""

from __future__ import annotations

import os
import subprocess
import threading
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from pathlib import Path
from queue import Empty, SimpleQueue
from types import TracebackType
from typing import IO, Any, Final, NoReturn

from openflowsheet.adapters.external.child_process import ChildProcess
from openflowsheet.adapters.external.launcher import (
    crash_text,
    exit_status,
    platform_refusal,
    scrubbed_environment,
)
from openflowsheet.adapters.external.protocol import KILL_GRACE_S, POLL_S, STDERR_FILE
from openflowsheet.adapters.external.unit_messages import (
    PROTOCOL,
    BadAnswerError,
    Opening,
    OtherProtocolError,
    read_answer,
    read_hello,
    read_line,
    read_opened,
    shown,
    written,
)
from openflowsheet.adapters.external.unit_program import ExternalProgram
from openflowsheet.numerics.solve_record import INTERRUPT_CHECK
from openflowsheet.registry.external import ExternalDescriptionError
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.external_block import (
    ExternalAnswer,
    ExternalFault,
    Purpose,
    Question,
)

__all__ = ["MAX_EXTERNAL_CALLS", "CallBudget", "ExternalSession", "SessionLimits"]

#: Distinct calls of one run, over all of its external units.
MAX_EXTERNAL_CALLS: Final = 2000
#: The time limits of section 4.1, seconds: the start, and a call without `time.limit_s`.
START_LIMIT_S: Final = 120.0
CALL_LIMIT_S: Final = 60.0
#: How long a child may take to end when it is asked to (K6).
END_LIMIT_S: Final = 2.0
#: The longest line that is read: a derivative of 1000 by 1000 has about 25 MB.
LINE_LIMIT: Final = 64 * 1024 * 1024
#: How much error output a child may write in a run: a log of every call fits, a full disk does not.
STDERR_LIMIT: Final = 64 * 1024 * 1024
#: What is read of the end of the child's error output.
TAIL: Final = 4096


class CallBudget:
    """The distinct calls that a run has left; its external units share one."""

    def __init__(self, limit: int = MAX_EXTERNAL_CALLS) -> None:
        self.limit = limit
        self.used = 0

    def take(self) -> bool:
        """Count one call more; whether there was one left."""
        if self.used >= self.limit:
            return False
        self.used += 1
        return True


@dataclass(frozen=True)
class SessionLimits:
    """Seconds: for the start (`hello` and `open` together), for a call (`None`: the
    description's), for the child to end by itself, and from TERM to KILL. `calls`: what the run
    has left, one object for all of its sessions."""

    start_s: float = START_LIMIT_S
    call_s: float | None = None
    end_s: float = END_LIMIT_S
    kill_grace_s: float = KILL_GRACE_S
    calls: CallBudget = field(default_factory=CallBudget)


class _Exchange:
    """Writes a request line and reads the answer line, in a thread of its own, so that the session
    can wait with a limit on every platform. `b""` stands for the end of the child's output."""

    def __init__(self, child: ChildProcess) -> None:
        self._child = child
        self._requests: SimpleQueue[bytes | None] = SimpleQueue()
        self.answers: SimpleQueue[bytes] = SimpleQueue()
        self._thread = threading.Thread(target=self._run, name="external-unit", daemon=True)
        self._thread.start()

    def ask(self, line: bytes) -> None:
        self._requests.put(line)

    def finish(self) -> None:
        """Ask the child to end: `close`, and the end of its standard input."""
        self._requests.put(None)

    def join(self) -> None:
        """Wait for the thread of an ended child and close the child's output. A process that the
        child left behind may hold the pipe open; the thread, a daemon, then stays with it."""
        self._requests.put(None)
        self._thread.join(timeout=POLL_S)
        if not self._thread.is_alive():
            self._output.close()

    @property
    def _output(self) -> IO[bytes]:
        assert self._child.process.stdout is not None
        return self._child.process.stdout

    def _run(self) -> None:
        while (line := self._requests.get()) is not None:
            answer = b""
            with suppress(OSError, ValueError):  # the child or its pipes are gone
                self._child.send(line)
                answer = self._output.readline(LINE_LIMIT)
            self.answers.put(answer)
        assert self._child.process.stdin is not None
        with suppress(OSError, ValueError):
            self._child.send(written({"message": "close"}))
            self._child.process.stdin.close()


class ExternalSession:
    """One running model (module docstring); a context manager, whose end is the child's. `unit`
    names the unit in every fault; `directory` is the session's own: made when absent, and refused
    when something is in it, since a file of another session can carry an answer to this one."""

    def __init__(
        self,
        unit: str,
        program: ExternalProgram,
        opening: Opening,
        directory: Path,
        limits: SessionLimits | None = None,
    ) -> None:
        self.unit = unit
        self.program = program
        self.opening = opening
        self.limits = limits or SessionLimits()
        #: The versions that the child gave of itself, and the seconds of each answered call.
        self.fingerprint: Mapping[str, str] = {}
        self.seconds: list[float] = []
        #: The fault that ended the session.
        self.fault: ExternalFault | None = None
        self._reports = tuple(program.description.document.get("reports", ()))
        self._call_s = self.limits.call_s or program.limit_s(CALL_LIMIT_S)
        self._asked = 0
        self._ended = False
        with self._typed("external_start_failed"):
            directory.mkdir(parents=True, exist_ok=True)
            if any(directory.iterdir()):
                reason = "the directory of the session is not empty"
                self._fail("external_start_failed", "nothing was started", reason=reason)
            self._directory = directory.resolve()
            self._child = self._spawn()
            self._exchange = _Exchange(self._child)
            opened = False  # a fault or an interrupt until then
            try:
                self._greet()
                opened = True
            finally:
                if not opened:
                    self._end()

    @property
    def pid(self) -> int:
        return self._child.process.pid

    # -- the start --------------------------------------------------------------------------------

    def _spawn(self) -> ChildProcess:
        refusal = platform_refusal()
        if refusal is not None:
            self._fail("external_start_failed", "nothing was started", reason=refusal)
        moved = self.program.moved_files()
        if moved:
            self._changed(f"the file {moved[0]} is not the one that was registered")
        root = self.program.environment_root or self._directory
        environment = scrubbed_environment(self._directory, root)
        # open until the end: its size is known also when the model has removed the file
        self._stderr = open(self._directory / STDERR_FILE, "wb")
        try:
            return ChildProcess.start(
                self.program.command(self._directory, environment["PATH"]),
                environment,
                (subprocess.PIPE, self._stderr),
                self._directory,
                self.limits.kill_grace_s,
            )
        except (OSError, ExternalDescriptionError) as error:
            self._stderr.close()
            self._fail("external_start_failed", "no child was started", reason=str(error))

    def _greet(self) -> None:
        """`hello` and `open`, within one limit."""
        deadline = time.monotonic() + self.limits.start_s
        request = {"message": "hello", "protocol": PROTOCOL}
        try:
            with self._reading():
                hello = read_hello(read_line(self._answer(request, deadline)))
        except OtherProtocolError as error:
            self._changed(str(error))
        if hello.description_sha256 != self.program.description.sha256:
            self._changed("the child reads another description than was registered")
        self.fingerprint = hello.fingerprint
        with self._reading():
            answer = read_line(self._answer(self.opening.message(), deadline))
            problem = read_opened(answer, self.opening)
        if problem is not None:
            self._fail("external_open_refused", "the model did not open", problem=problem)

    # -- a call -----------------------------------------------------------------------------------

    def __call__(self, question: Question, purpose: Purpose) -> ExternalAnswer:
        """The model's answer to u `question`, by `linearize` for the purpose `jacobian`."""
        if self.fault is not None:
            raise self.fault
        with self._typed("external_crashed"):
            answered = False
            try:
                _interrupted()  # first: after an interrupt, each further question is interrupted
                if self._ended:
                    self._fail("external_crashed", "the session has ended")
                answer = self._called(question, purpose == "jacobian")
                answered = True
            finally:
                if not answered:  # a fault, or the job's interrupt
                    self._end()
        return answer

    def _called(self, question: Question, slopes: bool) -> ExternalAnswer:
        if not self.limits.calls.take():
            limit = str(self.limits.calls.limit)
            self._fail("external_call_limit", "no call of the run is left", limit=limit)
        self._asked += 1
        kind = "linearize" if slopes else "calculate"
        request = {"message": kind, "id": self._asked, "u": list(question)}
        begun = time.monotonic()
        with self._reading():
            line = self._answer(request, begun + self._call_s)
            took = time.monotonic() - begun
            found = read_answer(read_line(line), self._asked, self.opening, self._reports, slopes)
        self.seconds.append(took)
        return found

    def _answer(self, request: Mapping[str, Any], deadline: float) -> bytes:
        """The line that answers `request`, complete; else the session's fault."""
        self._exchange.ask(written(request))
        while (line := self._awaited(self._child.process.poll() is not None)) is None:
            _interrupted()
            self._limit_stderr()
            if time.monotonic() >= deadline:
                self._fail("external_timeout", "no answer within the time limit")
        if len(line) >= LINE_LIMIT:
            raise BadAnswerError("line_length", f"a line of more than {LINE_LIMIT} bytes")
        if not line.endswith(b"\n"):
            self._crashed()
        self._limit_stderr()
        return line

    def _limit_stderr(self) -> None:
        if os.fstat(self._stderr.fileno()).st_size > STDERR_LIMIT:
            words = f"more than {STDERR_LIMIT} bytes of error output"
            raise BadAnswerError("stderr_size", words)

    def _awaited(self, gone: bool) -> bytes | None:
        """The next line, `b""` at the end of the output, or `None` when `POLL_S` has passed. A
        child that was `gone` before the wait has written all it will, also when a process that it
        left behind keeps its output open."""
        try:
            return self._exchange.answers.get(timeout=POLL_S)
        except Empty:
            return b"" if gone else None

    @contextmanager
    def _reading(self) -> Iterator[None]:
        """An answer that cannot be read ends the session: what follows it may answer anything."""
        try:
            yield
        except BadAnswerError as error:
            self._fail("external_answer_invalid", str(error), reason=error.reason)

    # -- the end ----------------------------------------------------------------------------------

    def close(self) -> None:
        """End the child in order: `close`, the end of its input, and up to `end_s` to go; then the
        kill chain. Does nothing when the session has ended."""
        if self._ended:
            return
        try:
            self._exchange.finish()
            with suppress(subprocess.TimeoutExpired):
                self._child.process.wait(timeout=self.limits.end_s)
        finally:  # also when Ctrl-C ends the wait
            self._end()

    def __enter__(self) -> ExternalSession:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        if error is None:
            self.close()
        else:
            self._end()

    def _end(self) -> None:
        """End the child now, and give back its pipes."""
        if self._ended:
            return
        self._ended = True
        try:
            self._child.terminate()
        finally:
            process = self._child.process
            if process.poll() is None:  # a second Ctrl-C, between TERM and KILL
                process.kill()
                process.wait()
            self._child.close()
            self._exchange.join()
            self._stderr.close()

    def _crashed(self) -> NoReturn:
        """The child's output has ended within an answer: the child is gone, or soon will be."""
        try:
            self._child.process.wait(timeout=self.limits.end_s)
            words = crash_text(*exit_status(self._child.process.returncode))
        except subprocess.TimeoutExpired:
            words = "it closed its output"
        self._fail("external_crashed", words + self._last_words())

    def _last_words(self) -> str:
        """The last line of the child's error output, for a person; none when the model has removed
        the file, which is in its own directory."""
        try:
            with open(self._directory / STDERR_FILE, "rb") as stream:
                size = stream.seek(0, 2)
                stream.seek(max(0, size - TAIL))
                lines = stream.read().decode("utf-8", errors="replace").strip().splitlines()
        except OSError:
            return ""
        return f"; its last words: {shown(lines[-1])}" if lines else ""

    @contextmanager
    def _typed(self, code: str) -> Iterator[None]:
        """Whatever else fails is a fault `code`, unless there is one already (module docstring)."""
        try:
            yield
        except ExternalFault:
            raise
        except Exception as error:
            if self.fault is not None:
                raise self.fault from error
            words = f"{type(error).__name__}: {shown(str(error))}"
            params = {"reason": words} if code == "external_start_failed" else {}
            self._fail(code, f"the exchange failed: {words}", **params)

    def _changed(self, words: str) -> NoReturn:
        self.fault = ExternalFault(Coded("external_environment_changed"), f"{self.unit}: {words}")
        raise self.fault

    def _fail(self, code: str, words: str, **params: str) -> NoReturn:
        self.fault = ExternalFault(Coded(code, {"unit": self.unit, **params}), words)
        raise self.fault


def _interrupted() -> None:
    """The cooperative check of the running job, which raises; none outside a job."""
    check = INTERRUPT_CHECK.get()
    if check is not None:
        check()
