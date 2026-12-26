"""Helpers for the external child's kill-chain tests and the CI job `reactor` (X07B-7), on every
platform. Not collected.

`ended` and `synthetic_children` read the process table without `/proc`; `child_venv` makes an
environment as the reactor's is made, whose `python.exe` on Windows is a redirector that starts
the interpreter as a second process.
"""

from __future__ import annotations

import ctypes
import os
import signal
import subprocess
import sys
import venv
from pathlib import Path

import numpy

SYNTHETIC = Path(__file__).resolve().parent / "support" / "synthetic_child.py"
#: What kills one process alone: SIGKILL, or on Windows `TerminateProcess`, which `os.kill` calls
#: for any signal number, with that number as the exit code.
KILL: int = getattr(signal, "SIGKILL", signal.SIGTERM)
#: The `multiprocessing` exit code of a worker ended by `os.kill(pid, KILL)`.
KILLED_WORKER_EXITCODE = KILL if sys.platform == "win32" else -KILL

_SYNCHRONIZE = 0x00100000
_ERROR_INVALID_PARAMETER = 87
_LIST_WINDOWS = (
    'Get-CimInstance Win32_Process | ForEach-Object { "$($_.ProcessId) - $($_.CommandLine)" }'
)


def _table() -> list[tuple[int, str, str]]:
    """Every process as `(pid, state, command line)`; Windows has no state and gives `-`."""
    if sys.platform == "win32":
        command = ["powershell", "-NoProfile", "-NonInteractive", "-Command", _LIST_WINDOWS]
    else:
        command = ["ps", "-A", "-ww", "-o", "pid=,stat=,args="]
    listing = subprocess.run(command, capture_output=True, check=True, timeout=60).stdout
    rows = []
    for line in listing.decode("utf-8", errors="replace").splitlines():
        fields = line.split(None, 2)
        if len(fields) == 3 and fields[0].isdigit():
            rows.append((int(fields[0]), fields[1], fields[2]))
    return rows


def synthetic_children() -> list[int]:
    """The live processes (no zombies) that run this checkout's synthetic child."""
    return [
        pid
        for pid, state, command in _table()
        if str(SYNTHETIC) in command and not state.startswith("Z")
    ]


def ended(pid: int) -> bool:
    """Whether the process `pid` has exited: gone, or a zombie nobody has reaped yet."""
    if sys.platform == "win32":
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
        kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
        handle = kernel32.OpenProcess(_SYNCHRONIZE, False, pid)
        if not handle:
            return ctypes.get_last_error() == _ERROR_INVALID_PARAMETER  # no such process
        try:
            return bool(kernel32.WaitForSingleObject(handle, 0) == 0)
        finally:
            kernel32.CloseHandle(handle)
    else:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True).stdout
        return state.strip()[:1] in (b"", b"Z")


def child_venv(directory: Path) -> Path:
    """A new environment in `directory` that also finds this interpreter's numpy; its python."""
    venv.EnvBuilder(with_pip=False, symlinks=sys.platform != "win32").create(directory)
    windows = sys.platform == "win32"
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    site = directory / ("Lib" if windows else f"lib/{version}") / "site-packages"
    numpy_home = Path(numpy.__file__).resolve().parents[1]
    (site / "openflowsheet-test.pth").write_text(f"{numpy_home}\n", encoding="utf-8")
    return directory / ("Scripts/python.exe" if windows else "bin/python")
