"""The launcher's child as a process: how it starts, takes its request and is ended, on POSIX and
on Windows (ADR 0033 D2 L1 and Amendment 1). What an attempt's end means is the launcher's.
"""

from __future__ import annotations

import errno
import os
import signal
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import IO, Final

from openflowsheet._platform import ChildJob, child_job, is_windows
from openflowsheet.canonical import file_sha256

__all__ = ["KILLED_EXIT_CODE", "WINDOWS_BOOTSTRAP", "ChildProcess", "windows_variables"]

#: The script that starts a child on Windows (its docstring says why).
WINDOWS_BOOTSTRAP: Final = Path(__file__).with_name("windows_child.py")
#: Windows: the exit code of a child the launcher ended; no signal exists to record there.
KILLED_EXIT_CODE: Final = 137


def windows_variables(attempt_dir: Path) -> dict[str, str]:
    """What a child needs on Windows besides, or in place of, the variables of POSIX: the system's
    own directories, the processor's names (Python's `platform` reads them when WMI does not
    answer), the attempt directory as home and temporary directory, and the bootstrap's hash."""
    root = os.environ.get("SystemRoot", r"C:\Windows")
    copied = ("SystemDrive", "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER")
    return {
        **{name: os.environ[name] for name in copied if name in os.environ},
        "SystemRoot": root,
        "PATH": rf"{root}\System32;{root}",
        "TEMP": str(attempt_dir),
        "TMP": str(attempt_dir),
        "USERPROFILE": str(attempt_dir),
        "OFS_BOOTSTRAP_SHA256": file_sha256(WINDOWS_BOOTSTRAP),
    }


class ChildProcess:
    """One started child: its `process`, its job on Windows, and `grace_s` from TERM to KILL."""

    def __init__(self, process: subprocess.Popen[bytes], grace_s: float) -> None:
        self.process = process
        self._grace_s = grace_s
        self._job: ChildJob | None = None

    @classmethod
    def start(
        cls,
        command: list[str],
        environment: Mapping[str, str],
        logs: tuple[IO[bytes] | int, IO[bytes]],
        cwd: Path,
        grace_s: float,
    ) -> ChildProcess:
        """Start `command` with its stdout and stderr in `logs`; `subprocess.PIPE` in place of the
        first makes the stdout a pipe, which the caller reads. The `OSError` of a refused spawn
        is raised, and so is that of a running child that cannot be put in its job, once it is
        killed."""
        stdout, stderr = logs
        # No `start_new_session`: the child stays in the worker's process group (L2).
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=stdout,
            stderr=stderr,
            cwd=cwd,
            env=environment,
            close_fds=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),  # Windows only
        )
        child = cls(process, grace_s)
        try:
            child._job = child_job(process.pid)
        except OSError as error:
            # A child that ended before it could be put in a job has an exit, read as any other.
            if process.poll() is None:
                child.terminate()
                child.close()
                raise OSError(f"no job for the child: {error}") from error
        return child

    def send(self, line: bytes) -> None:
        """Write the request line; a child already gone is no error (its exit status says why)."""
        assert self.process.stdin is not None
        try:
            self.process.stdin.write(line)
            self.process.stdin.flush()
        except OSError as error:
            _raise_unless_broken_pipe(error)

    def terminate(self) -> None:
        """SIGTERM, up to the grace for the child to go, then SIGKILL; always reaps. On Windows
        everything in the job ends at once, with exit code `KILLED_EXIT_CODE`."""
        process = self.process
        if process.poll() is not None:
            return
        if self._job is not None:
            self._job.terminate(KILLED_EXIT_CODE)
            process.wait()
            return
        process.send_signal(signal.SIGTERM)
        try:
            process.wait(timeout=self._grace_s)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    def close(self) -> None:
        """Close the job, which ends what is still in it, and the lifeline (stdin)."""
        if self._job is not None:
            self._job.close()
        assert self.process.stdin is not None
        try:
            self.process.stdin.close()
        except OSError as error:
            _raise_unless_broken_pipe(error)


def _raise_unless_broken_pipe(error: OSError) -> None:
    """Raise `error` unless it says that the child at the pipe's other end is gone; Windows may
    report that as EINVAL (as `subprocess` itself allows for)."""
    if not (isinstance(error, BrokenPipeError) or (is_windows() and error.errno == errno.EINVAL)):
        raise error
