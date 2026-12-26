"""The fallback bootstrap of gate K1 (`docs/design/X07b-c1-windows.md` section 3.1), measured by
`reactor_probe.py` on Windows and used by nothing else: as `windows_child.py`, but `sys.stdin`
polls the pipe with `PeekNamedPipe`, so that no read of it is ever pending."""

from __future__ import annotations

import ctypes
import os
import runpy
import sys
import time
from types import SimpleNamespace

POLL_S = 0.05


class PolledPipe:
    """The two calls a child makes on `sys.stdin.buffer`: `readline()` once and `read()`."""

    def __init__(self, descriptor: int) -> None:
        import msvcrt

        self._descriptor = descriptor
        self._handle = msvcrt.get_osfhandle(descriptor)
        self._pending = b""
        self._peek = ctypes.WinDLL("kernel32").PeekNamedPipe
        self._peek.argtypes = (
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_uint32),
            ctypes.c_void_p,
        )

    def _more(self) -> bytes:
        """What the pipe holds, once it holds something; empty when its writer has closed it."""
        waiting = ctypes.c_uint32()
        while self._peek(self._handle, None, 0, None, ctypes.byref(waiting), None):
            if waiting.value:
                return os.read(self._descriptor, waiting.value)
            time.sleep(POLL_S)
        return b""

    def readline(self) -> bytes:
        while b"\n" not in self._pending:
            more = self._more()
            if not more:
                break
            self._pending += more
        line, newline, self._pending = self._pending.partition(b"\n")
        return line + newline

    def read(self) -> bytes:
        while more := self._more():
            self._pending += more
        return self._pending


if __name__ == "__main__":
    private = os.dup(0)
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    os.close(null)
    sys.stdin = SimpleNamespace(buffer=PolledPipe(private))
    del sys.argv[0]
    runpy.run_path(sys.argv[0], run_name="__main__")
