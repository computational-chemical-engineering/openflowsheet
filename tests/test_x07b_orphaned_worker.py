"""X07B-11: a worker learns that its server died, on every platform.

- the Windows watch (`jobs.worker._owner_watch`) on a given parent sentinel: the worker goes on
  while that process lives and exits with `EXIT_OWNER_GONE` at the first check after its death,
  though `os.getppid()` did not change;
- the POSIX watch: an `os.getppid()` that is not the server's number, and no other sign, also when
  the server died before the watch began;
- `t07_process_support.gone` for a live process, an ended one nobody has waited for (a zombie on
  POSIX, a process object kept by an open handle on Windows) and a reaped one.

The whole path, a killed server and its real worker, is
`test_t07_w4c_process_executor.py::test_a_killed_server_leaves_owner_lost_and_its_worker_exits`.
"""

from __future__ import annotations

import multiprocessing
import os
import subprocess
import sys
import time
from multiprocessing import process as multiprocessing_process

import pytest
from t07_process_support import gone, wait_until

from openflowsheet.application.jobs import worker

SPAWN = multiprocessing.get_context("spawn")


class _ExitError(Exception):
    """`os._exit`, caught: its status."""


def _signal(monkeypatch: pytest.MonkeyPatch) -> worker._WorkerSignal:
    def leave(status: int) -> None:
        raise _ExitError(status)

    monkeypatch.setattr(os, "_exit", leave)
    return worker._WorkerSignal(SPAWN.Event(), SPAWN.Value("i", 0), worker._owner_watch())


def test_the_windows_watch_follows_the_parents_sentinel(monkeypatch: pytest.MonkeyPatch) -> None:
    server = SPAWN.Process(target=time.sleep, args=(600,))
    server.start()
    try:
        # `Process.sentinel` is what a spawned child gets of its parent: a process handle on
        # Windows, on POSIX a pipe that reads as closed once the process is dead.
        owner = multiprocessing_process._ParentProcess(  # type: ignore[attr-defined]
            "server", server.pid, server.sentinel
        )
        monkeypatch.setattr(worker, "is_windows", lambda: True)
        monkeypatch.setattr(multiprocessing, "parent_process", lambda: owner)
        signal_ = _signal(monkeypatch)
        parent = os.getppid()
        assert not signal_.is_set()
        server.kill()
        server.join(60.0)
        assert os.getppid() == parent
        with pytest.raises(_ExitError, match=f"^{worker.EXIT_OWNER_GONE}$"):
            signal_.is_set()
    finally:
        server.kill()
        server.join(60.0)


def _posix_watch(monkeypatch: pytest.MonkeyPatch, server: int, *seen: int) -> worker._WorkerSignal:
    """The POSIX watch of a worker of the process `server`, whose `os.getppid()` gives `seen`."""
    owner = multiprocessing_process._ParentProcess(  # type: ignore[attr-defined]
        "server", server, None
    )
    numbers = iter(seen)
    monkeypatch.setattr(worker, "is_windows", lambda: False)
    monkeypatch.setattr(multiprocessing, "parent_process", lambda: owner)
    monkeypatch.setattr(os, "getppid", lambda: next(numbers))
    return _signal(monkeypatch)


def test_the_posix_watch_is_the_parents_number(monkeypatch: pytest.MonkeyPatch) -> None:
    signal_ = _posix_watch(monkeypatch, 100, 100, 1)
    assert not signal_.is_set()
    with pytest.raises(_ExitError, match=f"^{worker.EXIT_OWNER_GONE}$"):
        signal_.is_set()


def test_a_server_dead_before_the_watch_began_is_noticed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Review N5: the worker's first look already finds another parent."""
    signal_ = _posix_watch(monkeypatch, 100, 1, 1)
    with pytest.raises(_ExitError, match=f"^{worker.EXIT_OWNER_GONE}$"):
        signal_.is_set()


def test_gone_for_a_live_an_unreaped_and_a_reaped_process() -> None:
    process = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
    try:
        assert not gone(process.pid)
        assert process.stdin is not None
        process.stdin.close()  # it ends by itself; nobody has waited for it
        wait_until(lambda: gone(process.pid), "the process to end")
        assert process.returncode is None
        if sys.platform != "win32":  # still in the process table, so `gone` read its state
            os.kill(process.pid, 0)
    finally:
        process.kill()
        process.wait(60.0)
    assert gone(process.pid)
